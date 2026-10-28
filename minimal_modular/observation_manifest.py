"""Evidence-grounded observation manifests for controlled extraction.

The manifest converts a paper-level cardinality hypothesis into explicit,
source-grounded observation identities before schema cells are populated. It
is schema agnostic: domain meaning remains in the locked schema and prompts.

Scientific safety rules implemented here:

* a matching count alone never makes a manifest complete;
* accepted observations need descriptors and source-verifiable evidence;
* long sources are scanned in overlapping windows instead of silently sliced;
* truncation and exhausted pagination make coverage incomplete; and
* observation IDs are semantic hashes, not response-order ordinals.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
from collections import Counter
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple


MANIFEST_SYSTEM_PROMPT = (
    "You are a scientific observation enumerator. Identify source-supported "
    "experimental observations before data extraction. Do not estimate, "
    "interpolate, digitize, or invent scientific values."
)

DEFAULT_SOURCE_WINDOW_CHARS = 80_000
DEFAULT_SOURCE_WINDOW_OVERLAP_CHARS = 4_000
DEFAULT_MANIFEST_PAGE_SIZE = 30
DEFAULT_MANIFEST_MAX_PAGES = 20


@dataclass
class ObservationSpec:
    observation_id: str
    descriptor: str
    dimensions: Dict[str, Any] = field(default_factory=dict)
    scope: Dict[str, Any] = field(default_factory=dict)
    evidence: List[Dict[str, Any]] = field(default_factory=list)
    target_availability: Dict[str, str] = field(default_factory=dict)
    confidence: Optional[float] = None
    risks: List[str] = field(default_factory=list)
    declared_id: Optional[str] = None

    @property
    def has_verified_evidence(self) -> bool:
        return any(bool(item.get("source_verified")) for item in self.evidence)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.observation_id,
            "declared_id": self.declared_id,
            "desc": self.descriptor,
            "dimensions": self.dimensions,
            "scope": self.scope,
            "evidence": self.evidence,
            "target_availability": self.target_availability,
            "confidence": self.confidence,
            "risks": self.risks,
            "identity_verified": bool(self.descriptor and self.has_verified_evidence),
        }


@dataclass
class ObservationManifest:
    status: str
    expected_count: int
    row_definition: str
    observations: List[ObservationSpec]
    issues: List[str]
    raw_response_text: Optional[str] = None
    raw_parsed_json: Optional[Dict[str, Any]] = None
    source_chars: int = 0
    chars_analyzed: int = 0
    coverage_complete: bool = True
    response_truncated: bool = False
    segments_scanned: int = 0
    segments_total: int = 0
    evidence_verification_required: bool = True
    raw_observation_count: int = 0
    identity_aliases_collapsed: int = 0
    scope_excluded_count: int = 0
    scope_unresolved_count: int = 0
    target_excluded_count: int = 0
    excluded_observations: List[Dict[str, Any]] = field(default_factory=list)

    @property
    def manifest_count(self) -> int:
        return len(self.observations)

    @property
    def grounded_count(self) -> int:
        return sum(
            1
            for observation in self.observations
            if observation.descriptor
            and observation.evidence
            and (
                not self.evidence_verification_required
                or observation.has_verified_evidence
            )
        )

    @property
    def complete(self) -> bool:
        return bool(
            self.status == "accepted"
            and self.manifest_count == self.expected_count
            and self.grounded_count == self.manifest_count
            and self.coverage_complete
            and not self.response_truncated
        )
    def to_dict(self) -> Dict[str, Any]:
        return {
            "status": self.status,
            "expected_count": self.expected_count,
            "manifest_count": self.manifest_count,
            "grounded_count": self.grounded_count,
            "complete": self.complete,
            "row_definition": self.row_definition,
            "issues": self.issues,
            "source_coverage": {
                "source_chars": self.source_chars,
                "chars_analyzed": self.chars_analyzed,
                "coverage_complete": self.coverage_complete,
                "segments_scanned": self.segments_scanned,
                "segments_total": self.segments_total,
                "response_truncated": self.response_truncated,
            },
            "evidence_verification_required": self.evidence_verification_required,
            "cardinality_controls": {
                "raw_observation_count": self.raw_observation_count,
                "identity_aliases_collapsed": self.identity_aliases_collapsed,
                "scope_excluded_count": self.scope_excluded_count,
                "scope_unresolved_count": self.scope_unresolved_count,
                "target_excluded_count": self.target_excluded_count,
            },
            "excluded_observations": self.excluded_observations,
            "observations": [observation.to_dict() for observation in self.observations],
            "raw_llm_response_text": self.raw_response_text,
            "raw_llm_parsed_json": self.raw_parsed_json,
        }


def manifest_incomplete_quality_flag(manifest_count: Any, expected_count: Any) -> str:
    """Distinguish evidence incompleteness from an actual count mismatch."""
    try:
        count_matches = int(manifest_count or 0) == int(expected_count or 0)
    except (TypeError, ValueError):
        count_matches = False
    return (
        "OBSERVATION_MANIFEST_EVIDENCE_INCOMPLETE"
        if count_matches
        else "OBSERVATION_MANIFEST_COUNT_MISMATCH"
    )


def resolve_extraction_mode(instructions: str) -> Dict[str, Optional[str]]:
    """Resolve explicit workflow authority without inferring permission to fit data."""
    mode = "source_reported"
    method: Optional[str] = None
    for line in (instructions or "").splitlines():
        match = re.match(r"^\s*EXTRACTION_MODE\s*[:=]\s*(.+?)\s*$", line, re.I)
        if match:
            requested = match.group(1).strip().casefold().replace("-", "_")
            if requested in {
                "source_reported",
                "profile_reconstruction",
                "evidence_routed",
            }:
                mode = requested
        method_match = re.match(r"^\s*RECONSTRUCTION_METHOD\s*[:=]\s*(.+?)\s*$", line, re.I)
        if method_match:
            method = method_match.group(1).strip() or None
    return {"mode": mode, "reconstruction_method": method}


def reconstruction_is_authorized(
    extraction_mode: str, reconstruction_method: Optional[str]
) -> bool:
    """Return whether deterministic profile reconstruction has explicit authority."""
    return bool(
        extraction_mode in {"profile_reconstruction", "evidence_routed"}
        and reconstruction_method
    )


def resolve_manifest_failure_policy(instructions: str, default: str = "review") -> str:
    """Resolve a prompt-level fail/review policy without reading scientific prose."""
    policy = default if default in {"review", "fail"} else "review"
    for line in (instructions or "").splitlines():
        match = re.match(
            r"^\s*MANIFEST_FAILURE_POLICY\s*[:=]\s*(review|fail)\s*$",
            line,
            re.I,
        )
        if match:
            policy = match.group(1).casefold()
    return policy


def resolve_scope_contract(instructions: str) -> Dict[str, Dict[str, Any]]:
    """Parse an explicit JSON scope contract from a single control line."""
    for line in (instructions or "").splitlines():
        match = re.match(r"^\s*SCOPE_CONTRACT_JSON\s*[:=]\s*(\{.*\})\s*$", line, re.I)
        if not match:
            continue
        try:
            parsed = json.loads(match.group(1))
        except json.JSONDecodeError as exc:
            raise ValueError(f"Invalid SCOPE_CONTRACT_JSON: {exc}") from exc
        if not isinstance(parsed, dict):
            raise ValueError("SCOPE_CONTRACT_JSON must be a JSON object")
        return {
            _clean_text(key).casefold(): value
            for key, value in parsed.items()
            if _clean_text(key) and isinstance(value, dict)
        }
    return {}


def resolve_identity_requirements(instructions: str) -> List[str]:
    """Parse required semantic-identity dimensions from an explicit control line."""
    for line in (instructions or "").splitlines():
        match = re.match(
            r"^\s*IDENTITY_REQUIRED_DIMENSIONS\s*[:=]\s*(.+?)\s*$", line, re.I
        )
        if match:
            return [
                _clean_text(value).casefold()
                for value in match.group(1).split(",")
                if _clean_text(value)
            ]
    return []


def _target_availability_issues(
    observations: Sequence[ObservationSpec],
    target_fields: Optional[Sequence[str]],
    extraction_mode: str,
    reconstruction_method: Optional[str],
) -> List[str]:
    """Identify target claims that the active workflow cannot recover numerically."""
    issues: List[str] = []
    targets = [str(field).strip().casefold() for field in (target_fields or []) if str(field).strip()]
    for observation in observations:
        availability = {
            str(key).strip().casefold(): str(value).strip().casefold()
            for key, value in (observation.target_availability or {}).items()
        }
        for target in targets:
            status = availability.get(target)
            if not status:
                issues.append(f"TARGET_AVAILABILITY_MISSING:{observation.observation_id}:{target}")
            elif status in {"missing", "uncertain"}:
                issues.append(f"TARGET_NOT_NUMERICALLY_AVAILABLE:{observation.observation_id}:{target}:{status}")
            elif status == "figure_only":
                issues.append(f"FIGURE_VALUE_RECOVERY_REQUIRED:{observation.observation_id}:{target}")
            elif status == "derived" and not reconstruction_is_authorized(
                extraction_mode, reconstruction_method
            ):
                issues.append(f"DERIVED_TARGET_NOT_ALLOWED:{observation.observation_id}:{target}")
    derived_requested = any(
        str(value).strip().casefold() == "derived"
        for observation in observations
        for value in (observation.target_availability or {}).values()
    )
    if (
        extraction_mode in {"profile_reconstruction", "evidence_routed"}
        and derived_requested
        and not reconstruction_method
    ):
        issues.append("RECONSTRUCTION_METHOD_MISSING")
    return issues


def _clean_text(value: Any) -> str:
    return " ".join(str(value or "").strip().split())


def _parse_json_object(response_text: str) -> Dict[str, Any]:
    text = (response_text or "").strip()
    if text.startswith("```"):
        first_newline = text.find("\n")
        if first_newline >= 0:
            text = text[first_newline + 1 :]
        if text.rstrip().endswith("```"):
            text = text.rstrip()[:-3].rstrip()
    start = text.find("{")
    end = text.rfind("}") + 1
    if start < 0 or end <= start:
        raise ValueError("Observation manifest response contains no JSON object")
    parsed = json.loads(text[start:end])
    if not isinstance(parsed, dict):
        raise ValueError("Observation manifest response must be a JSON object")
    return parsed


def _normalized_mapping(value: Any) -> Dict[str, Any]:
    if not isinstance(value, dict):
        return {}
    return {_clean_text(key): item for key, item in value.items() if _clean_text(key)}


def _normalized_identity_value(value: Any) -> Any:
    """Normalize identity dimensions without turning provenance into identity."""
    if isinstance(value, dict):
        return {
            _clean_text(key).casefold(): _normalized_identity_value(item)
            for key, item in sorted(value.items(), key=lambda pair: _clean_text(pair[0]).casefold())
            if _clean_text(key)
        }
    if isinstance(value, (list, tuple, set)):
        normalized = [_normalized_identity_value(item) for item in value]
        return sorted(normalized, key=lambda item: json.dumps(item, sort_keys=True, default=str))
    if isinstance(value, str):
        return _clean_text(value).casefold()
    return value


def _canonical_identity_tokens(value: Any) -> List[str]:
    """Return order-independent tokens for a free-text identity component.

    Mixture and profile labels often change word order and abbreviations across
    a table and a figure even when both objects describe the same experiment.
    This normalizer resolves only transparent spelling and unit aliases. It
    retains material, numeric, exposure, specimen and replicate tokens.
    """
    text = _clean_text(value).casefold()
    if not text:
        return []
    substitutions = (
        (r"\bnormal[\s_-]*weight(?:ed)?(?:[\s_-]+aggregate|[\s_-]+concrete)?\b", " normalweight "),
        (r"\bnwac?\b", " normalweight "),
        (r"\blight[\s_-]*weight(?:ed)?(?:[\s_-]+aggregate|[\s_-]+concrete)?\b", " lightweight "),
        (r"\blwac?\b", " lightweight "),
        (r"\b(\d+(?:\.\d+)?)\s*(?:years?|yrs?|yr|y)\b", r" \1 year "),
        (r"\b(\d+(?:\.\d+)?)\s*(?:months?|mos?|mo)\b", r" \1 month "),
        (r"\b(\d+(?:\.\d+)?)\s*(?:days?|d)\b", r" \1 day "),
    )
    for pattern, replacement in substitutions:
        text = re.sub(pattern, replacement, text)
    stopwords = {"the", "and", "with", "of", "at"}
    tokens: List[str] = []
    for token in re.findall(r"[a-z]+|\d+(?:\.\d+)?", text):
        if token in stopwords:
            continue
        if re.fullmatch(r"\d+(?:\.\d+)?", token):
            numeric = token.rstrip("0").rstrip(".") if "." in token else token
            token = numeric or "0"
        tokens.append(token)
    return sorted(tokens)


def _profile_residual_tokens(
    profile_id: Any,
    mixture_id: Any,
    exposure_zone: Any,
    duration_id: Any,
) -> List[str]:
    """Retain profile information not already encoded by mixture, zone or age."""
    # A table/figure/page number describes where an observation was found, not
    # what the observation scientifically is. Remove only those locator phrases
    # before tokenization. Panel, series, marker, specimen, surface, orientation
    # and replicate terms remain identity-bearing.
    profile_text = _clean_text(profile_id).casefold()
    profile_text = re.sub(
        r"\b(?:table|tbl\.?|figure|fig\.?|page|equation|eq\.?)\s*"
        r"(?:no\.?\s*)?(?:[a-z]\s*)?\d+[a-z]?(?:\s*\([a-z0-9]+\))?",
        " ",
        profile_text,
        flags=re.I,
    )
    profile_text = re.sub(
        r"\b(?:table|tbl|figure|fig|page|equation|eq)\b",
        " ",
        profile_text,
        flags=re.I,
    )
    profile = Counter(_canonical_identity_tokens(profile_text))
    redundant = Counter(
        _canonical_identity_tokens(mixture_id)
        + _canonical_identity_tokens(exposure_zone)
        + _canonical_identity_tokens(duration_id)
    )
    residual = profile - redundant
    return sorted(residual.elements())


def _composite_identity_alias_payload(
    observation: ObservationSpec,
) -> Optional[Dict[str, Any]]:
    """Build a conservative alias key for the standard four-part identity.

    profile_id contributes only residual information beyond mixture, exposure
    and duration. A specimen, site, surface, orientation or replicate token
    therefore remains identity-bearing, while a repeated composite label does
    not create a second observation merely because its word order changed.
    """
    dimensions = {
        _clean_text(key).casefold(): value
        for key, value in (observation.dimensions or {}).items()
        if _clean_text(key)
    }
    required = {"mixture_id", "exposure_zone", "duration_id", "profile_id"}
    if not required.issubset(dimensions):
        return None
    payload: Dict[str, Any] = {
        "mixture_id": _canonical_identity_tokens(dimensions["mixture_id"]),
        "exposure_zone": _canonical_identity_tokens(dimensions["exposure_zone"]),
        "duration_id": _canonical_identity_tokens(dimensions["duration_id"]),
        "profile_residual": _profile_residual_tokens(
            dimensions["profile_id"],
            dimensions["mixture_id"],
            dimensions["exposure_zone"],
            dimensions["duration_id"],
        ),
    }
    if not all(payload[field] for field in ("mixture_id", "exposure_zone", "duration_id")):
        return None
    payload["additional_dimensions"] = {
        key: _normalized_identity_value(value)
        for key, value in sorted(dimensions.items())
        if key not in required
    }
    return payload


def _composite_identity_alias_signature(
    observation: ObservationSpec,
) -> Optional[str]:
    payload = _composite_identity_alias_payload(observation)
    if payload is None:
        return None
    encoded = json.dumps(payload, sort_keys=True, ensure_ascii=False, default=str)
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def _normalize_search_text(value: Any) -> str:
    return " ".join(re.findall(r"[a-z0-9]+", _clean_text(value).casefold()))


def _table_locator_tokens(locator: str, label: str) -> List[str]:
    """Return source-visible tokens from a table locator.

    LLMs sometimes prefix a valid table locator with a synthetic ordinal such
    as ``Row 11``.  That ordinal is not evidence and must not participate in
    verification.  Numeric age and target tokens remain informative, including
    single-digit values that the general prose matcher intentionally ignores.
    """
    visible_locator = _normalize_search_text(locator)
    normalized_label = _normalize_search_text(label)
    if normalized_label:
        visible_locator = re.sub(
            rf"\b{re.escape(normalized_label)}\b", " ", visible_locator, count=1
        )
    visible_locator = re.sub(r"\brow\s+\d+\b", " ", visible_locator)
    stopwords = {
        "the", "and", "for", "from", "with", "into", "row", "rows",
        "column", "columns", "page", "pages", "table", "figure", "fig",
        "section", "paragraph", "supplement", "supplementary", "series",
        "value", "values", "age", "at",
    }
    return list(dict.fromkeys(
        token
        for token in visible_locator.split()
        if token not in stopwords and (token.isdigit() or len(token) >= 2)
    ))


def _table_evidence_match(
    label: str,
    locator: str,
    normalized_source: str,
) -> Optional[Tuple[bool, str, List[str]]]:
    """Verify a table row inside a bounded table-labelled source region.

    Markdown and PDF text extraction commonly emit a group label once and
    leave subsequent rows blank.  Verification therefore anchors the exact
    table label first, then checks the row-specific locator terms within the
    same bounded table region.  It never treats a paper-wide token match as
    sufficient evidence.
    """
    normalized_label = _normalize_search_text(label)
    if not normalized_label or normalized_label not in normalized_source:
        return None
    row_tokens = _table_locator_tokens(locator, label)
    if len(row_tokens) < 2:
        return None

    source_tokens = normalized_source.split()
    label_tokens = normalized_label.split()
    label_size = len(label_tokens)
    normalized_locator = _normalize_search_text(locator)
    age_match = re.search(r"\b(\d+)\s+(months?|years?)\b", normalized_locator)
    label_number = label_tokens[-1] if label_tokens and label_tokens[-1].isdigit() else None
    label_positions = [
        index
        for index in range(0, max(0, len(source_tokens) - label_size + 1))
        if source_tokens[index : index + label_size] == label_tokens
    ]
    for label_position in label_positions:
        # A 1,200-token table region accommodates multi-column PDF text and
        # repeated group rows while preventing matches elsewhere in the paper.
        region_start = max(0, label_position - 40)
        region_end = min(len(source_tokens), label_position + 1200)
        for index in range(label_position + label_size, region_end - 1):
            if (
                source_tokens[index] == "table"
                and source_tokens[index + 1].isdigit()
                and source_tokens[index + 1] != label_number
            ):
                region_end = index
                break
        region_tokens = source_tokens[region_start:region_end]
        region_text = " ".join(region_tokens)
        if age_match and age_match.group(0) not in region_text:
            continue
        region_set = set(region_tokens)
        globally_matched = [token for token in row_tokens if token in region_set]
        if len(globally_matched) < min(2, len(row_tokens)):
            continue

        # Require row terms to co-occur locally.  The 241-token span supports
        # continuation rows whose mixture label is printed only on the first
        # row of a table block.
        required = min(3, len(row_tokens))
        anchor = min(globally_matched, key=lambda token: region_tokens.count(token))
        for position, token in enumerate(region_tokens):
            if token != anchor:
                continue
            nearby = set(region_tokens[max(0, position - 120) : position + 121])
            local_matches = [candidate for candidate in row_tokens if candidate in nearby]
            if len(local_matches) >= required:
                return True, "table_locator_terms_nearby", sorted(local_matches)
    return False, "no_local_table_row_match", []


def _evidence_match(item: Dict[str, Any], source_text: str) -> Tuple[bool, str, List[str]]:
    """Lexically verify that a claimed locator occurs in converted source text."""
    normalized_source = _normalize_search_text(source_text)
    if not normalized_source:
        return False, "source_unavailable", []

    locator = _normalize_search_text(item.get("locator"))
    if not locator:
        return False, "missing_locator", []
    kind = _normalize_search_text(item.get("kind"))
    label = _normalize_search_text(item.get("label"))
    # Figure series names, line styles, and marker identities frequently exist
    # only in the page image and therefore cannot co-occur in converted text.
    # An explicit figure label anchors the observation to a real source object;
    # the downstream document-vision stage must still verify and digitize the
    # claimed series before any reconstructed target can be accepted.
    if kind == "figure" and label and label in normalized_source:
        return True, "figure_label_exact_visual_verification_required", [label]
    if kind == "table":
        table_match = _table_evidence_match(
            item.get("label") or "",
            item.get("locator") or "",
            normalized_source,
        )
        if table_match is not None:
            return table_match
    stopwords = {
        "the", "and", "for", "from", "with", "into", "row", "rows", "column",
        "columns", "page", "pages", "table", "figure", "fig", "section",
        "paragraph", "supplement", "supplementary", "series", "value", "values", "age",
        # Manifest locators may describe blank table cells as continuation rows
        # under a preceding mixture header. These are structural words, not
        # source evidence tokens. Retaining them makes an otherwise grounded
        # locator fail solely because the source table leaves the cells blank.
        "continuation", "under",
    }
    locator_parts = locator.split()
    informative_locator_tokens = [
        token for token in locator.split() if token not in stopwords and len(token) >= 2
    ]
    # Structural pairs such as "Table 2" and "row M1" are jointly precise
    # even though their individual words are generic. Count the pairs, not a
    # bare early "Table 2" label, as locator information.
    for index, token in enumerate(locator_parts[:-1]):
        if token in {"table", "figure", "fig", "page", "row", "column"}:
            informative_locator_tokens.append(f"{token}:{locator_parts[index + 1]}")
    if len(set(informative_locator_tokens)) >= 2 and locator in normalized_source:
        return True, "locator_exact", [locator]

    # Converted tables retain a group label only on the first row and leave
    # subsequent mixture cells blank. Verify continuation locators inside the
    # explicitly named table block: the table label must exist, and at least
    # two source-visible identity terms such as mixture and exposure time must
    # occur within the bounded block that follows it.
    label_parts = label.split()
    bounded_locator_tokens = list(
        dict.fromkeys(
            token
            for token in locator_parts
            if token not in stopwords and len(token) >= 2
        )
    )
    if label_parts and len(bounded_locator_tokens) >= 2:
        source_tokens = normalized_source.split()
        label_width = len(label_parts)
        for position in range(0, len(source_tokens) - label_width + 1):
            if source_tokens[position : position + label_width] != label_parts:
                continue
            block = set(source_tokens[position : position + 500])
            block_matches = [
                token for token in bounded_locator_tokens if token in block
            ]
            if len(block_matches) >= min(2, len(bounded_locator_tokens)):
                return True, "label_bounded_locator_terms", sorted(block_matches)

    combined = _normalize_search_text(
        f"{item.get('label') or ''} {item.get('locator') or ''}"
    )
    unique_tokens = list(
        dict.fromkeys(
            token
            for token in combined.split()
            if token not in stopwords and len(token) >= 2
        )
    )
    source_tokens = normalized_source.split()
    source_token_set = set(source_tokens)
    globally_matched = [token for token in unique_tokens if token in source_token_set]
    if len(unique_tokens) < 2:
        return False, "locator_too_weak", globally_matched

    # Paper-wide token presence is too weak for scientific grounding. Require
    # locator terms to co-occur in a bounded local span.
    required = min(3, len(unique_tokens))
    if len(globally_matched) < required:
        return False, "no_local_source_match", sorted(globally_matched)
    # LLM locators can contain transparent structural descriptors such as
    # "age" even when the converted table exposes only the corresponding
    # value. Anchor on a source-visible token, then require multiple locator
    # terms to co-occur locally. Never choose an absent token as the anchor.
    anchor = min(globally_matched, key=lambda token: source_tokens.count(token))
    for position, token in enumerate(source_tokens):
        if token != anchor:
            continue
        nearby = set(source_tokens[max(0, position - 40) : position + 41])
        local_matches = [candidate for candidate in unique_tokens if candidate in nearby]
        if len(local_matches) >= required:
            return True, "locator_terms_nearby", sorted(local_matches)
    return False, "no_local_source_match", sorted(globally_matched)


def _normalized_evidence(value: Any, source_text: Optional[str] = None) -> List[Dict[str, Any]]:
    evidence: List[Dict[str, Any]] = []
    if isinstance(value, dict):
        value = [value]
    if not isinstance(value, list):
        return evidence
    for item in value:
        if isinstance(item, str):
            locator = _clean_text(item)
            item = {"kind": "unspecified", "locator": locator} if locator else {}
        if not isinstance(item, dict):
            continue
        normalized = {
            "kind": _clean_text(item.get("kind") or item.get("type") or "unspecified"),
            "label": _clean_text(item.get("label")),
            "locator": _clean_text(item.get("locator") or item.get("location")),
        }
        if not (normalized["label"] or normalized["locator"]):
            continue
        if source_text is not None:
            verified, method, matched_terms = _evidence_match(normalized, source_text)
            normalized["source_verified"] = verified
            normalized["verification_method"] = method
            normalized["matched_terms"] = matched_terms
        else:
            normalized["source_verified"] = False
            normalized["verification_method"] = "not_checked"
            normalized["matched_terms"] = []
        evidence.append(normalized)
    return evidence


def _identity_payload(observation: ObservationSpec) -> Dict[str, Any]:
    dimensions = _normalized_identity_value(observation.dimensions)
    # Scientific identity is independent of where the observation appears.
    # Evidence is provenance and may legitimately include a table, figure and
    # narrative occurrence for one profile. A descriptor is only a fallback
    # when no structured identity dimensions were returned.
    return (
        {"dimensions": dimensions}
        if dimensions
        else {"descriptor": _clean_text(observation.descriptor).casefold()}
    )


def _merge_evidence(left: List[Dict[str, Any]], right: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    merged: List[Dict[str, Any]] = []
    seen = set()
    for item in list(left or []) + list(right or []):
        key = json.dumps(
            {
                "kind": _clean_text(item.get("kind")).casefold(),
                "label": _clean_text(item.get("label")).casefold(),
                "locator": _clean_text(item.get("locator")).casefold(),
            },
            sort_keys=True,
            ensure_ascii=False,
        )
        if key in seen:
            continue
        seen.add(key)
        merged.append(dict(item))
    return merged


def _merge_observation_alias(kept: ObservationSpec, alias: ObservationSpec) -> None:
    kept.evidence = _merge_evidence(kept.evidence, alias.evidence)
    for field_name, value in (alias.scope or {}).items():
        current = kept.scope.get(field_name)
        if current is None or current == "" or current == []:
            kept.scope[field_name] = value
        elif _normalized_identity_value(current) != _normalized_identity_value(value):
            # Binder constituents are a set-valued scope field. Preserve the
            # conservative union across corroborating aliases: if either route
            # names a disallowed binder, the executable allowed-subset rule will
            # exclude the observation. Do not turn two individually eligible
            # lists into an unresolved value merely because one route omitted a
            # constituent.
            if (
                field_name == "binder_constituents"
                and isinstance(current, list)
                and isinstance(value, list)
            ):
                kept.scope[field_name] = list(dict.fromkeys(current + value))
            else:
                kept.scope[field_name] = None
            kept.risks.append(f"SCOPE_CONFLICT:{field_name}")
    availability_rank = {
        "missing": 0,
        "uncertain": 1,
        "derived": 2,
        "figure_only": 3,
        "reported": 4,
    }
    for target, status in (alias.target_availability or {}).items():
        current = kept.target_availability.get(target)
        if current is None or availability_rank.get(
            _clean_text(status).casefold(), -1
        ) > availability_rank.get(_clean_text(current).casefold(), -1):
            kept.target_availability[target] = status
    kept.risks = list(dict.fromkeys(list(kept.risks or []) + list(alias.risks or [])))
    if alias.confidence is not None:
        kept.confidence = max(
            alias.confidence,
            kept.confidence if kept.confidence is not None else alias.confidence,
        )


def _collapse_identity_aliases(
    observations: Sequence[ObservationSpec],
) -> Tuple[List[ObservationSpec], List[Dict[str, Any]]]:
    """Merge repeated evidence routes for the same semantic observation."""
    kept: List[ObservationSpec] = []
    by_signature: Dict[str, ObservationSpec] = {}
    by_composite_alias: Dict[str, ObservationSpec] = {}
    aliases: List[Dict[str, Any]] = []
    for observation in observations:
        signature = _signature(observation)
        existing = by_signature.get(signature)
        composite_alias = _composite_identity_alias_signature(observation)
        if existing is None and composite_alias is not None:
            existing = by_composite_alias.get(composite_alias)
        if existing is None:
            by_signature[signature] = observation
            if composite_alias is not None:
                by_composite_alias[composite_alias] = observation
            kept.append(observation)
            continue
        aliases.append(
            {
                "kept_declared_id": existing.declared_id,
                "alias_declared_id": observation.declared_id,
                "signature": signature,
                "composite_alias_signature": composite_alias,
            }
        )
        _merge_observation_alias(existing, observation)
        by_signature[signature] = existing
        if composite_alias is not None:
            by_composite_alias[composite_alias] = existing
    return kept, aliases


def _scope_value_state(
    value: Any,
    rule: Dict[str, Any],
    *,
    field_name: str = "",
) -> str:
    """Return eligible, excluded, or unresolved for one scope field."""
    if value is None or value == "" or value == []:
        return "unresolved"
    normalized = _normalized_identity_value(value)

    def _token(item: Any) -> str:
        return json.dumps(
            _normalized_identity_value(item),
            sort_keys=True,
            ensure_ascii=False,
            default=str,
        )

    values = normalized if isinstance(normalized, list) else [normalized]
    if "allowed" in rule:
        allowed = {_token(item) for item in rule.get("allowed") or []}
        return (
            "eligible"
            if values and all(_token(item) in allowed for item in values)
            else "excluded"
        )
    if "allowed_subset" in rule:
        allowed = {_token(item) for item in rule.get("allowed_subset") or []}
        return (
            "eligible"
            if values and all(_token(item) in allowed for item in values)
            else "excluded"
        )
    if isinstance(normalized, list):
        if len(normalized) != 1:
            return "unresolved"
        normalized = normalized[0]
    try:
        numeric = float(normalized)
    except (TypeError, ValueError):
        return "unresolved" if ("min" in rule or "max" in rule) else "eligible"
    minimum = float(rule["min"]) if "min" in rule else None
    # A 360-day campaign is the conventional short calendar representation of
    # one year. The corpus contract explicitly keeps a reported one-year
    # campaign when day conversion is slightly below 1.0. Bound that exception
    # to this named field, a one-year threshold, and approximately five days;
    # it must not relax any other numeric scope rule.
    minimum_tolerance = float(rule.get("min_tolerance", 0) or 0)
    if (
        field_name == "nominal_exposure_years"
        and minimum == 1.0
        and "min_tolerance" not in rule
    ):
        minimum_tolerance = 0.014
    if minimum is not None and numeric < minimum - minimum_tolerance:
        return "excluded"
    if "max" in rule and numeric > float(rule["max"]):
        return "excluded"
    return "eligible"


def _partition_by_scope(
    observations: Sequence[ObservationSpec],
    scope_contract: Dict[str, Dict[str, Any]],
) -> Tuple[List[ObservationSpec], List[Dict[str, Any]], List[Dict[str, Any]]]:
    eligible: List[ObservationSpec] = []
    excluded: List[Dict[str, Any]] = []
    unresolved: List[Dict[str, Any]] = []
    for observation in observations:
        excluded_fields: List[str] = []
        unresolved_fields: List[str] = []
        for field_name, rule in scope_contract.items():
            state = _scope_value_state(
                observation.scope.get(field_name),
                rule,
                field_name=field_name,
            )
            if state == "excluded":
                excluded_fields.append(field_name)
            elif state == "unresolved":
                unresolved_fields.append(field_name)
        record = {
            "observation": observation.to_dict(),
            "excluded_fields": excluded_fields,
            "unresolved_fields": unresolved_fields,
        }
        if unresolved_fields:
            unresolved.append(record)
        elif excluded_fields:
            excluded.append(record)
        else:
            eligible.append(observation)
    return eligible, excluded, unresolved


def _partition_by_target_support(
    observations: Sequence[ObservationSpec],
    target_fields: Optional[Sequence[str]],
    extraction_mode: str,
    reconstruction_method: Optional[str],
) -> Tuple[List[ObservationSpec], List[Dict[str, Any]]]:
    """Remove objects that cannot supply the declared same-identity target set."""
    targets = [
        str(field).strip().casefold()
        for field in (target_fields or [])
        if str(field).strip()
    ]
    if not targets:
        return list(observations), []
    eligible: List[ObservationSpec] = []
    excluded: List[Dict[str, Any]] = []
    for observation in observations:
        availability = {
            str(key).strip().casefold(): str(value).strip().casefold()
            for key, value in (observation.target_availability or {}).items()
        }
        unavailable: List[str] = []
        for target in targets:
            state = availability.get(target)
            if not state or state in {"missing", "uncertain"}:
                unavailable.append(target)
            elif state == "derived" and not reconstruction_is_authorized(
                extraction_mode, reconstruction_method
            ):
                unavailable.append(target)
        if unavailable:
            excluded.append({
                "observation": observation.to_dict(),
                "unavailable_targets": unavailable,
            })
        else:
            eligible.append(observation)
    return eligible, excluded


def _signature(observation: ObservationSpec) -> str:
    encoded = json.dumps(
        _identity_payload(observation), sort_keys=True, ensure_ascii=False, default=str
    )
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def _assign_stable_ids(observations: Sequence[ObservationSpec]) -> List[str]:
    signatures = [_signature(observation) for observation in observations]
    totals: Dict[str, int] = {}
    seen: Dict[str, int] = {}
    for signature in signatures:
        totals[signature] = totals.get(signature, 0) + 1
    assigned: List[str] = []
    for observation, signature in zip(observations, signatures):
        base = f"obs_{signature[:16]}"
        if totals[signature] > 1:
            seen[signature] = seen.get(signature, 0) + 1
            base = f"{base}_r{seen[signature]:03d}"
        observation.observation_id = base
        assigned.append(base)
    return assigned


def _absolute_evidence_anchors(
    observation: ObservationSpec,
    segment: Dict[str, Any],
) -> List[int]:
    """Return exact absolute evidence anchors resolved inside a source segment.

    Automatic overlap deduplication is intentionally stricter than lexical
    evidence verification: two observations are aliases only when their
    semantic identity matches *and* an evidence phrase resolves to the same
    absolute source position. If that cannot be shown, both observations are
    preserved for review.
    """
    segment_text = str(segment.get("text") or "")
    lowered = segment_text.casefold()
    segment_start = int(segment.get("start") or 0)
    anchors: List[int] = []
    for item in observation.evidence:
        if not isinstance(item, dict) or not item.get("source_verified"):
            continue
        for field_name in ("locator", "label"):
            phrase = " ".join(str(item.get(field_name) or "").split()).casefold()
            if len(phrase) < 3:
                continue
            start = 0
            while start < len(lowered):
                position = lowered.find(phrase, start)
                if position < 0:
                    break
                anchors.append(segment_start + position)
                start = position + max(1, len(phrase))
            if anchors:
                # A specific locator outranks a generic table/figure label.
                break
    return sorted(set(anchors))


def parse_observation_manifest(
    response_text: str,
    expected_count: int,
    *,
    source_text: Optional[str] = None,
    require_verified_evidence: bool = False,
    coverage_complete: bool = True,
    source_chars: Optional[int] = None,
    chars_analyzed: Optional[int] = None,
    response_truncated: bool = False,
    target_fields: Optional[Sequence[str]] = None,
    extraction_mode: str = "source_reported",
    reconstruction_method: Optional[str] = None,
    scope_contract: Optional[Dict[str, Dict[str, Any]]] = None,
) -> ObservationManifest:
    parsed = _parse_json_object(response_text)
    raw_observations = parsed.get("observations") or parsed.get("rows") or []
    if not isinstance(raw_observations, list):
        raw_observations = []

    observations: List[ObservationSpec] = []
    issues: List[str] = []
    for index, item in enumerate(raw_observations, 1):
        if not isinstance(item, dict):
            issues.append(f"NON_OBJECT_OBSERVATION:{index}")
            continue
        declared_id = _clean_text(item.get("id")) or None
        descriptor = _clean_text(
            item.get("descriptor")
            or item.get("description")
            or item.get("desc")
            or item.get("label")
        )
        dimensions = _normalized_mapping(item.get("dimensions"))
        scope = {
            _clean_text(key).casefold(): value
            for key, value in _normalized_mapping(item.get("scope")).items()
        }
        evidence = _normalized_evidence(item.get("evidence"), source_text=source_text)
        target_availability = {
            key: _clean_text(value)
            for key, value in _normalized_mapping(
                item.get("target_availability") or item.get("targets")
            ).items()
        }
        raw_confidence = item.get("confidence")
        try:
            confidence = (
                max(0.0, min(1.0, float(raw_confidence)))
                if raw_confidence is not None
                else None
            )
        except (TypeError, ValueError):
            confidence = None
            issues.append(f"INVALID_CONFIDENCE:item={index}")
        risks = (
            [_clean_text(risk) for risk in item.get("risks", []) if _clean_text(risk)]
            if isinstance(item.get("risks"), list)
            else []
        )
        observations.append(
            ObservationSpec(
                observation_id="",
                declared_id=declared_id,
                descriptor=descriptor,
                dimensions=dimensions,
                scope=scope,
                evidence=evidence,
                target_availability=target_availability,
                confidence=confidence,
                risks=risks,
            )
        )

    raw_observation_count = len(observations)
    observations, aliases = _collapse_identity_aliases(observations)
    if aliases:
        issues.append(f"MANIFEST_IDENTITY_ALIASES_COLLAPSED:count={len(aliases)}")
    observations, scope_excluded, scope_unresolved = _partition_by_scope(
        observations, scope_contract or {}
    )
    for record in scope_excluded:
        declared_id = record["observation"].get("declared_id") or ""
        issues.append(
            "OUT_OF_SCOPE_OBSERVATION_EXCLUDED:"
            f"declared_id={declared_id},fields={','.join(record['excluded_fields'])}"
        )
    for record in scope_unresolved:
        declared_id = record["observation"].get("declared_id") or ""
        issues.append(
            "SCOPE_VALUE_MISSING:"
            f"declared_id={declared_id},fields={','.join(record['unresolved_fields'])}"
        )
    observations, target_excluded = _partition_by_target_support(
        observations, target_fields, extraction_mode, reconstruction_method
    )
    for record in target_excluded:
        declared_id = record["observation"].get("declared_id") or ""
        issues.append(
            "TARGET_UNAVAILABLE_OBSERVATION_EXCLUDED:"
            f"declared_id={declared_id},targets={','.join(record['unavailable_targets'])}"
        )
    _assign_stable_ids(observations)
    issues.extend(_target_availability_issues(
        observations, target_fields, extraction_mode, reconstruction_method
    ))
    signatures: Dict[str, List[str]] = {}
    for observation in observations:
        if not observation.descriptor:
            issues.append(f"MISSING_DESCRIPTOR:{observation.observation_id}")
        if not observation.evidence:
            issues.append(f"MISSING_EVIDENCE:{observation.observation_id}")
        elif require_verified_evidence and not observation.has_verified_evidence:
            issues.append(f"UNVERIFIED_EVIDENCE:{observation.observation_id}")
        signatures.setdefault(_signature(observation), []).append(observation.observation_id)

    for repeated_ids in signatures.values():
        if len(repeated_ids) > 1:
            issues.append("REPEATED_MANIFEST_SIGNATURE:" + ",".join(repeated_ids))
    if len(observations) != int(expected_count):
        issues.append(
            f"MANIFEST_COUNT_MISMATCH:expected={expected_count},actual={len(observations)}"
        )
    if not coverage_complete:
        issues.append("SOURCE_COVERAGE_INCOMPLETE")
    if response_truncated:
        issues.append("MANIFEST_RESPONSE_TRUNCATED")
    row_definition = _clean_text(parsed.get("row_definition"))
    if not row_definition:
        issues.append("MISSING_ROW_DEFINITION")

    requested_status = _clean_text(parsed.get("status") or "accepted").casefold()
    blocking_prefixes = (
        "NON_OBJECT_OBSERVATION:", "MISSING_DESCRIPTOR:", "MISSING_EVIDENCE:",
        "UNVERIFIED_EVIDENCE:", "MANIFEST_COUNT_MISMATCH:",
        "REPEATED_MANIFEST_SIGNATURE:", "SOURCE_COVERAGE_INCOMPLETE",
        "MANIFEST_RESPONSE_TRUNCATED", "MISSING_ROW_DEFINITION",
        "TARGET_AVAILABILITY_MISSING:", "TARGET_NOT_NUMERICALLY_AVAILABLE:",
        "FIGURE_VALUE_RECOVERY_REQUIRED:", "DERIVED_TARGET_NOT_ALLOWED:",
        "RECONSTRUCTION_METHOD_MISSING",
        "SCOPE_VALUE_MISSING:",
    )
    blocking = any(issue.startswith(blocking_prefixes) for issue in issues)
    status = "accepted" if requested_status == "accepted" and not blocking else "partial"
    actual_source_chars = len(source_text or "") if source_chars is None else int(source_chars)
    actual_chars_analyzed = actual_source_chars if chars_analyzed is None else int(chars_analyzed)
    return ObservationManifest(
        status=status,
        expected_count=int(expected_count),
        row_definition=row_definition,
        observations=observations,
        issues=issues,
        raw_response_text=response_text,
        raw_parsed_json=parsed,
        source_chars=actual_source_chars,
        chars_analyzed=actual_chars_analyzed,
        coverage_complete=coverage_complete,
        response_truncated=response_truncated,
        segments_scanned=1 if actual_chars_analyzed else 0,
        segments_total=1 if actual_source_chars else 0,
        evidence_verification_required=require_verified_evidence,
        raw_observation_count=raw_observation_count,
        identity_aliases_collapsed=len(aliases),
        scope_excluded_count=len(scope_excluded),
        scope_unresolved_count=len(scope_unresolved),
        target_excluded_count=len(target_excluded),
        excluded_observations=scope_excluded + scope_unresolved + target_excluded,
    )


def segment_source_content(
    source_text: str,
    window_chars: int = DEFAULT_SOURCE_WINDOW_CHARS,
    overlap_chars: int = DEFAULT_SOURCE_WINDOW_OVERLAP_CHARS,
) -> List[Dict[str, Any]]:
    """Return overlapping, position-labelled windows covering the whole source."""
    text = source_text or ""
    if not text:
        return []
    window_chars = max(10_000, int(window_chars))
    overlap_chars = max(0, min(int(overlap_chars), window_chars // 3))
    if len(text) <= window_chars:
        return [{"index": 1, "start": 0, "end": len(text), "text": text}]

    windows: List[Dict[str, Any]] = []
    start = 0
    while start < len(text):
        hard_end = min(len(text), start + window_chars)
        end = hard_end
        if hard_end < len(text):
            newline = text.rfind("\n", start + window_chars // 2, hard_end)
            if newline > start:
                end = newline + 1
        windows.append(
            {"index": len(windows) + 1, "start": start, "end": end, "text": text[start:end]}
        )
        if end >= len(text):
            break
        start = max(start + 1, end - overlap_chars)
    return windows


def build_observation_manifest_prompt(
    instructions: str,
    pdf_text: str,
    expected_count: int,
    row_definition: str,
    schema_fields: Optional[Sequence[str]] = None,
    target_fields: Optional[Sequence[str]] = None,
    enforce_expected_count: bool = True,
    *,
    row_count_reasoning: str = "",
    segment_index: int = 1,
    segment_total: int = 1,
    segment_start: int = 0,
    segment_end: Optional[int] = None,
    page_number: int = 1,
    page_size: int = DEFAULT_MANIFEST_PAGE_SIZE,
    prior_observations: Optional[Sequence[Dict[str, Any]]] = None,
) -> str:
    fields = list(schema_fields or [])
    targets = list(target_fields or [])
    cardinality_task = (
        f"Across all manifest pages, enumerate exactly {int(expected_count)} source-supported "
        "observations represented by the supplied internal benchmark count. Never invent an object."
        if enforce_expected_count
        else (
            f"A separate counter proposed {int(expected_count)} observations for the whole source. "
            "Treat that number as an unverified hypothesis and independently enumerate every "
            "source-supported observation."
        )
    )
    prior = list(prior_observations or [])
    end = len(pdf_text) if segment_end is None else int(segment_end)
    mode = resolve_extraction_mode(instructions)
    if mode["mode"] == "profile_reconstruction":
        target_manifest_rules = """8. Enumerate every distinct source-reported experimental profile eligible for the declared reconstruction method, even when its declared targets are not already reported numerically.
9. A curve or profile with a grounded figure/series identity is source-supported evidence. Mark reconstructable targets as derived; uncertainty in later digitization or fitting is a risk, not a reason to omit the observation from this manifest.
10. Do not shrink the experimental profile universe to the subset with already-reported fitted target values. Digitization, fitting, and threshold acceptance occur later, independently for each manifested profile."""
    elif mode["mode"] == "evidence_routed":
        target_manifest_rules = """8. Enumerate each distinct source-supported experimental observation when every declared target is recoverable through at least one authorized route: supplied supplementary data, table/text reporting, directly readable figure values, or deterministic profile reconstruction under the declared method.
9. Classify each declared target independently as reported, figure_only, derived, missing, or uncertain. Mixed routes within one observation are permitted when target identity remains the same.
10. Mark a target derived only when an experimental depth-concentration profile has a grounded figure/series identity and the declared reconstruction method can be applied. Later digitization or fitting failure is a review outcome, not permission to fabricate a value.
11. Exclude observations whose declared target status is missing or uncertain after the full-source search. Preserve actionable supplementary-file referrals for the router without guessing a file, DOI, or URL."""
    else:
        target_manifest_rules = """8. When target fields are declared, include an observation only when every declared target is source-supported for that same observation identity.
9. Ancillary measurements, expected ages, and conditions with a missing or uncertain declared target remain review candidates and must not enter the extraction manifest.
10. For each declared target, state reported, figure_only, derived, missing, or uncertain in target_availability. Do not omit a declared target key."""
    scope_contract = resolve_scope_contract(instructions)
    identity_requirements = resolve_identity_requirements(instructions)
    return f"""EXTRACTION MODE:
{mode['mode']}

RECONSTRUCTION METHOD:
{mode['reconstruction_method'] or '(none authorized)'}

LOCKED SCHEMA FIELDS:
{json.dumps(fields, ensure_ascii=False)}

DECLARED TARGET FIELDS:
{json.dumps(targets, ensure_ascii=False)}

EXECUTABLE SCOPE CONTRACT:
{json.dumps(scope_contract, ensure_ascii=False, sort_keys=True)}

REQUIRED IDENTITY DIMENSIONS:
{json.dumps(identity_requirements, ensure_ascii=False)}

EXTRACTION INSTRUCTIONS:
{instructions or "(No additional instructions provided)"}

SELECTED ROW DEFINITION:
{row_definition or "Derive one explicit observation definition from the instructions."}

COUNTER'S SOURCE-DERIVED UNIVERSE RATIONALE:
{row_count_reasoning or "(No additional source-derived universe rationale supplied.)"}

SOURCE WINDOW {segment_index} OF {segment_total} (characters {segment_start}:{end}):
{pdf_text}

TASK:
{cardinality_task}
This response is manifest page {page_number}. Return at most {int(page_size)} NEW observations
supported in the supplied source window. If more remain in this window, set "has_more" to true.

OBSERVATIONS ALREADY RETURNED FOR THIS WINDOW:
{json.dumps(prior[-max(1, int(page_size) * 2):], ensure_ascii=False, default=str)}

CARDINALITY RULES:
1. Do not pad, truncate, merge, or repeat observations merely to match the counter hypothesis.
2. One object represents one unique combination required by the selected row definition.
3. Preserve repeated mixtures when duration, exposure, specimen, replicate, method, or reported response differs.
4. Do not merge observations because their mixture-design fields are equal.
5. Do not invent placeholder observations.
6. Identify values reported only in figures as figure evidence. Do not digitize them in this phase.
7. Every observation requires a source locator such as a table and row, figure and series, page and paragraph, or supplementary-file location.
{target_manifest_rules}
12. figure_only identifies a direct-figure recovery candidate; it does not assert that a numeric value has been recovered.
13. derived targets require profile_reconstruction or evidence_routed mode and an explicit reconstruction method.
14. When the counter rationale lists exact source-visible dimension values, do not introduce a new mixture, age, zone, treatment, or method absent from both that rationale and the source.
15. Evidence location is provenance, not observation identity. Repeated table, figure, caption, or prose appearances of the same experimental identity are corroborating evidence for one observation.
16. Populate every required identity dimension using a source label. If a figure contains separately recoverable specimen/profile markers, enumerate the individual markers; do not substitute a plotted mean or summary curve.
17. Populate every executable scope field. Use a scalar for allowed rules, an array for allowed_subset rules, and one numeric scalar for min/max rules. Use source-supported values only. Do not classify an out-of-scope object as eligible merely to match the preliminary count.
18. If source_provenance is controlled, classify observations explicitly attributed to a prior publication or external study as secondary_or_reproduced. Do not emit them as current_study observations merely because the current PDF replots them.

OUTPUT JSON:
{{
  "status": "accepted",
  "has_more": false,
  "row_definition": "one mixture × one exposure condition × one duration × one reported response set",
  "observations": [
    {{
      "id": "source-label-if-available",
      "descriptor": "concise observation description",
      "dimensions": {{"dimension": "reported label or value"}},
      "scope": {{"scope field": "contract value"}},
      "evidence": [{{"kind": "table|text|figure|supplement", "label": "Table 2", "locator": "row M1, column 1 year"}}],
      "target_availability": {{"target field": "reported|figure_only|derived|missing|uncertain"}},
      "confidence": 0.0,
      "risks": []
    }}
  ]
}}

Return JSON only."""


def _response_is_truncated(response: Dict[str, Any]) -> bool:
    reason = response.get("_finish_reason")
    if not reason:
        choices = response.get("choices") or []
        if choices:
            reason = choices[0].get("finish_reason")
    return str(reason or "") in {
        "length", "max_tokens", "MAX_TOKENS", "FINISH_REASON_MAX_TOKENS"
    }


def _observation_summary(observation: ObservationSpec) -> Dict[str, Any]:
    return {
        "declared_id": observation.declared_id,
        "descriptor": observation.descriptor,
        "dimensions": observation.dimensions,
        "scope": observation.scope,
        "evidence": [
            {"kind": item.get("kind"), "label": item.get("label"), "locator": item.get("locator")}
            for item in observation.evidence
        ],
    }


def resolve_observation_plan(
    row_count_result: Any,
    *,
    allow_grounded_count_revision: bool = False,
    allow_figure_recovery: bool = False,
) -> Dict[str, Any]:
    """Choose a controlled manifest plan without allowing partial shrinkage."""
    if not row_count_result or row_count_result.winner_count <= 0:
        return {
            "planned_rows": 0,
            "candidate_specs": [],
            "controlled_specs": [],
            "manifest_ready": False,
            "counter_revised": False,
        }
    total_rows = int(row_count_result.winner_count)
    candidate_specs = list(row_count_result.row_descriptions or [])
    manifest_count = int(row_count_result.manifest_count or 0)
    count_matches = manifest_count == total_rows
    source_chars = int(row_count_result.manifest_source_chars or 0)
    chars_analyzed = int(row_count_result.manifest_chars_analyzed or 0)
    structurally_grounded = bool(
        candidate_specs
        and len(candidate_specs) == manifest_count
        and row_count_result.manifest_grounded_count == manifest_count
        and row_count_result.manifest_coverage_complete is True
        and source_chars > 0
        and chars_analyzed >= source_chars
        and row_count_result.manifest_response_truncated is False
    )
    # A blind manifest may expand a preliminary count when it provides more
    # grounded identities. It may shrink only when every removed candidate is
    # accounted for by executable scope exclusion or semantic alias collapse.
    upward_revision = manifest_count > total_rows
    downward_revision = manifest_count < total_rows
    raw_observation_count = int(
        getattr(row_count_result, "manifest_raw_observation_count", 0) or 0
    )
    identity_aliases_collapsed = int(
        getattr(row_count_result, "manifest_identity_aliases_collapsed", 0) or 0
    )
    scope_excluded_count = int(
        getattr(row_count_result, "manifest_scope_excluded_count", 0) or 0
    )
    scope_unresolved_count = int(
        getattr(row_count_result, "manifest_scope_unresolved_count", 0) or 0
    )
    target_excluded_count = int(
        getattr(row_count_result, "manifest_target_excluded_count", 0) or 0
    )
    explained_downward_revision = bool(
        downward_revision
        and raw_observation_count == total_rows
        and scope_unresolved_count == 0
        and raw_observation_count
        == (
            manifest_count
            + identity_aliases_collapsed
            + scope_excluded_count
            + target_excluded_count
        )
    )
    manifest_issues = list(getattr(row_count_result, "manifest_issues", None) or [])
    figure_recovery_issues = [
        issue for issue in manifest_issues
        if issue.startswith("FIGURE_VALUE_RECOVERY_REQUIRED:")
    ]
    nonblocking_control_prefixes = (
        "MANIFEST_IDENTITY_ALIASES_COLLAPSED:",
        "MANIFEST_OVERLAP_ALIAS_COLLAPSED:",
        "MANIFEST_PAGINATION_ALIAS_COLLAPSED:",
        "OUT_OF_SCOPE_OBSERVATION_EXCLUDED:",
        "TARGET_UNAVAILABLE_OBSERVATION_EXCLUDED:",
    )
    figure_recovery_only_partial = bool(
        figure_recovery_issues
        and all(
            issue.startswith("FIGURE_VALUE_RECOVERY_REQUIRED:")
            or issue.startswith(nonblocking_control_prefixes)
            for issue in manifest_issues
        )
    )
    count_mismatch_reported = any(
        issue.startswith("MANIFEST_COUNT_MISMATCH:") for issue in manifest_issues
    )
    disallowed_issue_prefixes = (
        "NON_OBJECT_OBSERVATION:", "MISSING_DESCRIPTOR:", "MISSING_EVIDENCE:",
        "UNVERIFIED_EVIDENCE:", "REPEATED_MANIFEST_SIGNATURE:",
        "MANIFEST_PAGE_FAILED:", "MANIFEST_PAGINATION_STALLED:",
        "MANIFEST_MAX_PAGES_REACHED:", "SOURCE_COVERAGE_INCOMPLETE",
        "MANIFEST_RESPONSE_TRUNCATED", "MISSING_ROW_DEFINITION",
        "TARGET_AVAILABILITY_MISSING:", "TARGET_NOT_NUMERICALLY_AVAILABLE:",
        "DERIVED_TARGET_NOT_ALLOWED:",
        "RECONSTRUCTION_METHOD_MISSING", "SCOPE_VALUE_MISSING:",
        "IDENTITY_DIMENSION_MISSING:",
    )
    has_disallowed_manifest_issue = any(
        issue.startswith(disallowed_issue_prefixes) for issue in manifest_issues
    )
    manifest_status = str(getattr(row_count_result, "manifest_status", "") or "")
    status_allows_control = bool(
        manifest_status == "accepted"
        or (
            manifest_status == "partial"
            and allow_figure_recovery
            and figure_recovery_only_partial
        )
        or (
            manifest_status == "partial"
            and allow_grounded_count_revision
            and upward_revision
            and count_mismatch_reported
            and not has_disallowed_manifest_issue
        )
        or (
            manifest_status == "partial"
            and allow_grounded_count_revision
            and explained_downward_revision
            and count_mismatch_reported
            and not has_disallowed_manifest_issue
        )
    )
    manifest_ready = bool(
        structurally_grounded
        and status_allows_control
        and not has_disallowed_manifest_issue
        and (
            count_matches
            or (
                allow_grounded_count_revision
                and (upward_revision or explained_downward_revision)
            )
        )
    )
    planned_rows = (
        manifest_count
        if manifest_ready and not count_matches
        else total_rows
    )
    return {
        "planned_rows": planned_rows,
        "candidate_specs": candidate_specs,
        "controlled_specs": candidate_specs if manifest_ready else [],
        "manifest_ready": manifest_ready,
        "counter_revised": bool(manifest_ready and not count_matches),
        "revision_direction": (
            "up" if manifest_ready and upward_revision
            else "down" if manifest_ready and explained_downward_revision
            else "none"
        ),
        "revision_accounting": {
            "preliminary_rows": total_rows,
            "raw_manifest_observations": raw_observation_count,
            "identity_aliases_collapsed": identity_aliases_collapsed,
            "scope_excluded": scope_excluded_count,
            "scope_unresolved": scope_unresolved_count,
            "target_excluded": target_excluded_count,
            "controlled_rows": manifest_count,
        },
    }


def run_observation_manifest_phase(
    pdf_text: str,
    instructions: str,
    expected_count: int,
    row_definition: str,
    llm_call_fn: Callable[..., Dict[str, Any]],
    schema_fields: Optional[Sequence[str]] = None,
    target_fields: Optional[Sequence[str]] = None,
    use_cache: bool = True,
    max_retries: int = 1,
    enforce_expected_count: bool = False,
    row_count_reasoning: str = "",
) -> ObservationManifest:
    """Enumerate and verify a complete source manifest using bounded responses."""
    window_chars = int(os.environ.get("OBSERVATION_MANIFEST_WINDOW_CHARS", DEFAULT_SOURCE_WINDOW_CHARS))
    overlap_chars = int(
        os.environ.get("OBSERVATION_MANIFEST_WINDOW_OVERLAP_CHARS", DEFAULT_SOURCE_WINDOW_OVERLAP_CHARS)
    )
    page_size = max(1, int(os.environ.get("OBSERVATION_MANIFEST_PAGE_SIZE", DEFAULT_MANIFEST_PAGE_SIZE)))
    max_pages = max(1, int(os.environ.get("OBSERVATION_MANIFEST_MAX_PAGES", DEFAULT_MANIFEST_MAX_PAGES)))
    mode = resolve_extraction_mode(instructions)
    scope_contract = resolve_scope_contract(instructions)
    identity_requirements = resolve_identity_requirements(instructions)
    segments = segment_source_content(pdf_text, window_chars, overlap_chars)
    if not segments:
        return ObservationManifest(
            status="failed", expected_count=int(expected_count), row_definition=row_definition,
            observations=[], issues=["MANIFEST_GENERATION_FAILED:empty source content"],
            source_chars=0, chars_analyzed=0, coverage_complete=False,
            segments_scanned=0, segments_total=0,
        )

    segment_lookup = {int(segment["index"]): segment for segment in segments}
    collected: List[Tuple[int, ObservationSpec]] = []
    raw_responses: List[str] = []
    raw_pages: List[Dict[str, Any]] = []
    issues: List[str] = []
    segments_scanned = 0
    scanned_ranges: List[Tuple[int, int]] = []
    coverage_complete = True
    any_truncated = False
    row_definitions: List[str] = []
    page_aliases_collapsed = 0
    pagination_aliases_collapsed = 0
    overlap_aliases_collapsed = 0

    for segment in segments:
        prior: List[Dict[str, Any]] = []
        segment_prior_signatures = set()
        segment_complete = False
        for page_number in range(1, max_pages + 1):
            base_prompt = build_observation_manifest_prompt(
                instructions=instructions, pdf_text=segment["text"],
                expected_count=expected_count, row_definition=row_definition,
                schema_fields=schema_fields, target_fields=target_fields,
                enforce_expected_count=enforce_expected_count,
                row_count_reasoning=row_count_reasoning,
                segment_index=segment["index"], segment_total=len(segments),
                segment_start=segment["start"], segment_end=segment["end"],
                page_number=page_number, page_size=page_size,
                prior_observations=prior,
            )
            best_page: Optional[ObservationManifest] = None
            best_has_more = False
            page_error: Optional[str] = None
            page_was_truncated = False

            for attempt in range(max(0, int(max_retries)) + 1):
                prompt = base_prompt
                if attempt:
                    prompt += (
                        "\n\nRETRY: The previous page was invalid or truncated. Return compact JSON, "
                        "at most the requested page size, with short descriptors and locators."
                    )
                try:
                    response = llm_call_fn(
                        system_prompt=MANIFEST_SYSTEM_PROMPT, user_prompt=prompt,
                        use_cache=use_cache, cache_write_only=bool(attempt), temperature=0,
                    )
                    if _response_is_truncated(response):
                        page_was_truncated = True
                        page_error = "provider stopped at token limit"
                        continue
                    response_text = response.get("choices", [{}])[0].get("message", {}).get("content", "")
                    candidate = parse_observation_manifest(
                        response_text, expected_count=expected_count, source_text=segment["text"],
                        require_verified_evidence=True, coverage_complete=False,
                        source_chars=len(pdf_text), chars_analyzed=len(segment["text"]),
                        target_fields=target_fields,
                        extraction_mode=str(mode["mode"]),
                        reconstruction_method=mode["reconstruction_method"],
                    )
                    raw_responses.append(response_text)
                    if candidate.row_definition:
                        row_definitions.append(candidate.row_definition)
                    grounded = candidate.grounded_count
                    best_grounded = best_page.grounded_count if best_page is not None else -1
                    if best_page is None or (grounded, -len(candidate.issues)) > (
                        best_grounded, -len(best_page.issues)
                    ):
                        best_page = candidate
                        best_has_more = bool(candidate.raw_parsed_json.get("has_more"))
                    if grounded == candidate.manifest_count:
                        break
                except Exception as exc:
                    page_error = str(exc)

            if best_page is None:
                coverage_complete = False
                any_truncated = any_truncated or page_was_truncated
                issues.append(
                    f"MANIFEST_PAGE_FAILED:segment={segment['index']},page={page_number},"
                    f"error={page_error or 'unknown'}"
                )
                break

            page_observations = best_page.observations
            page_aliases_collapsed += int(best_page.identity_aliases_collapsed or 0)
            raw_pages.append({
                "segment": segment["index"], "page": page_number,
                "has_more": best_has_more, "observations": len(page_observations),
                "grounded": best_page.grounded_count,
            })
            before = len(collected)
            for observation in page_observations:
                signature = _signature(observation)
                if signature in segment_prior_signatures:
                    pagination_aliases_collapsed += 1
                    for collected_segment, existing in collected:
                        if (
                            collected_segment == segment["index"]
                            and _signature(existing) == signature
                        ):
                            _merge_observation_alias(existing, observation)
                            break
                    issues.append(
                        "MANIFEST_PAGINATION_ALIAS_COLLAPSED:"
                        f"segment={segment['index']},declared_id={observation.declared_id or ''}"
                    )
                    continue

                current_anchors = set(_absolute_evidence_anchors(observation, segment))
                overlap_alias: Optional[ObservationSpec] = None
                for collected_segment, existing in collected:
                    if collected_segment == segment["index"] or _signature(existing) != signature:
                        continue
                    previous_segment = segment_lookup[collected_segment]
                    ranges_overlap = bool(
                        max(int(previous_segment["start"]), int(segment["start"]))
                        < min(int(previous_segment["end"]), int(segment["end"]))
                    )
                    if not ranges_overlap:
                        continue
                    existing_anchors = set(
                        _absolute_evidence_anchors(existing, previous_segment)
                    )
                    if current_anchors and existing_anchors and current_anchors.intersection(
                        existing_anchors
                    ):
                        overlap_alias = existing
                        break
                if overlap_alias is not None:
                    _merge_observation_alias(overlap_alias, observation)
                    overlap_aliases_collapsed += 1
                    issues.append(
                        "MANIFEST_OVERLAP_ALIAS_COLLAPSED:"
                        f"kept={overlap_alias.declared_id or overlap_alias.observation_id},"
                        f"alias={observation.declared_id or ''},segment={segment['index']}"
                    )
                    continue
                collected.append((segment["index"], observation))
                prior.append(_observation_summary(observation))
            segment_prior_signatures.update(_signature(item) for item in page_observations)
            added = len(collected) - before

            if not best_has_more and len(page_observations) < page_size:
                segment_complete = True
                break
            if page_number > 1 and added == 0:
                issues.append(
                    f"MANIFEST_PAGINATION_STALLED:segment={segment['index']},page={page_number}"
                )
                coverage_complete = False
                break
        else:
            issues.append(f"MANIFEST_MAX_PAGES_REACHED:segment={segment['index']}")
            coverage_complete = False

        if segment_complete:
            segments_scanned += 1
            scanned_ranges.append((segment["start"], segment["end"]))
        else:
            coverage_complete = False

    collected_observations = [observation for _, observation in collected]
    observations, cross_page_aliases = _collapse_identity_aliases(collected_observations)
    alias_count = (
        page_aliases_collapsed
        + pagination_aliases_collapsed
        + overlap_aliases_collapsed
        + len(cross_page_aliases)
    )
    if alias_count:
        issues.append(f"MANIFEST_IDENTITY_ALIASES_COLLAPSED:count={alias_count}")

    observations, scope_excluded, scope_unresolved = _partition_by_scope(
        observations, scope_contract
    )
    for record in scope_excluded:
        declared_id = record["observation"].get("declared_id") or ""
        issues.append(
            "OUT_OF_SCOPE_OBSERVATION_EXCLUDED:"
            f"declared_id={declared_id},fields={','.join(record['excluded_fields'])}"
        )
    for record in scope_unresolved:
        declared_id = record["observation"].get("declared_id") or ""
        issues.append(
            "SCOPE_VALUE_MISSING:"
            f"declared_id={declared_id},fields={','.join(record['unresolved_fields'])}"
        )
    observations, target_excluded = _partition_by_target_support(
        observations,
        target_fields,
        str(mode["mode"]),
        mode["reconstruction_method"],
    )
    for record in target_excluded:
        declared_id = record["observation"].get("declared_id") or ""
        issues.append(
            "TARGET_UNAVAILABLE_OBSERVATION_EXCLUDED:"
            f"declared_id={declared_id},targets={','.join(record['unavailable_targets'])}"
        )

    _assign_stable_ids(observations)
    for observation in observations:
        normalized_dimensions = {
            _clean_text(key).casefold(): value
            for key, value in observation.dimensions.items()
            if _clean_text(key)
        }
        missing_dimensions = [
            field_name
            for field_name in identity_requirements
            if field_name not in normalized_dimensions
            or normalized_dimensions.get(field_name) is None
            or normalized_dimensions.get(field_name) == ""
        ]
        if missing_dimensions:
            issues.append(
                "IDENTITY_DIMENSION_MISSING:"
                f"{observation.observation_id}:{','.join(missing_dimensions)}"
            )
    issues.extend(_target_availability_issues(
        observations,
        target_fields,
        str(mode["mode"]),
        mode["reconstruction_method"],
    ))
    signatures: Dict[str, List[str]] = {}
    for observation in observations:
        signatures.setdefault(_signature(observation), []).append(observation.observation_id)
        if not observation.descriptor:
            issues.append(f"MISSING_DESCRIPTOR:{observation.observation_id}")
        if not observation.evidence:
            issues.append(f"MISSING_EVIDENCE:{observation.observation_id}")
        elif not observation.has_verified_evidence:
            issues.append(f"UNVERIFIED_EVIDENCE:{observation.observation_id}")
    for repeated_ids in signatures.values():
        if len(repeated_ids) > 1:
            issues.append("REPEATED_MANIFEST_SIGNATURE:" + ",".join(repeated_ids))
    if len(observations) != int(expected_count):
        issues.append(f"MANIFEST_COUNT_MISMATCH:expected={expected_count},actual={len(observations)}")
    if not coverage_complete:
        issues.append("SOURCE_COVERAGE_INCOMPLETE")
    if any_truncated:
        issues.append("MANIFEST_RESPONSE_TRUNCATED")

    blocking_prefixes = (
        "MISSING_DESCRIPTOR:", "MISSING_EVIDENCE:", "UNVERIFIED_EVIDENCE:",
        "REPEATED_MANIFEST_SIGNATURE:", "MANIFEST_COUNT_MISMATCH:",
        "MANIFEST_PAGE_FAILED:",
        "MANIFEST_PAGINATION_STALLED:", "MANIFEST_MAX_PAGES_REACHED:",
        "SOURCE_COVERAGE_INCOMPLETE", "MANIFEST_RESPONSE_TRUNCATED",
        "TARGET_AVAILABILITY_MISSING:", "TARGET_NOT_NUMERICALLY_AVAILABLE:",
        "FIGURE_VALUE_RECOVERY_REQUIRED:", "DERIVED_TARGET_NOT_ALLOWED:",
        "RECONSTRUCTION_METHOD_MISSING", "SCOPE_VALUE_MISSING:",
        "IDENTITY_DIMENSION_MISSING:",
    )
    status = "partial" if any(issue.startswith(blocking_prefixes) for issue in issues) else "accepted"
    chars_analyzed = 0
    for start, end in sorted(scanned_ranges):
        if chars_analyzed == 0:
            chars_analyzed = end - start
            covered_end = end
            continue
        if start <= covered_end:
            chars_analyzed += max(0, end - covered_end)
        else:
            chars_analyzed += end - start
        covered_end = max(covered_end, end)
    selected_row_definition = row_definition or next(
        (definition for definition in row_definitions if definition), ""
    )
    if not selected_row_definition:
        issues.append("MISSING_ROW_DEFINITION")
        status = "partial"
    return ObservationManifest(
        status=status, expected_count=int(expected_count),
        row_definition=selected_row_definition, observations=observations,
        issues=list(dict.fromkeys(issues)),
        raw_response_text="\n\n--- MANIFEST PAGE ---\n\n".join(raw_responses),
        raw_parsed_json={"pages": raw_pages}, source_chars=len(pdf_text),
        chars_analyzed=chars_analyzed, coverage_complete=coverage_complete,
        response_truncated=any_truncated, segments_scanned=segments_scanned,
        segments_total=len(segments),
        evidence_verification_required=True,
        raw_observation_count=(
            len(observations)
            + alias_count
            + len(scope_excluded)
            + len(scope_unresolved)
            + len(target_excluded)
        ),
        identity_aliases_collapsed=alias_count,
        scope_excluded_count=len(scope_excluded),
        scope_unresolved_count=len(scope_unresolved),
        target_excluded_count=len(target_excluded),
        excluded_observations=scope_excluded + scope_unresolved + target_excluded,
    )
