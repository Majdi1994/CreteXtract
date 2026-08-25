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
            "observations": [observation.to_dict() for observation in self.observations],
            "raw_llm_response_text": self.raw_response_text,
            "raw_llm_parsed_json": self.raw_parsed_json,
        }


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


def _normalize_search_text(value: Any) -> str:
    return " ".join(re.findall(r"[a-z0-9]+", _clean_text(value).casefold()))


def _evidence_match(item: Dict[str, Any], source_text: str) -> Tuple[bool, str, List[str]]:
    """Lexically verify that a claimed locator occurs in converted source text."""
    normalized_source = _normalize_search_text(source_text)
    if not normalized_source:
        return False, "source_unavailable", []

    locator = _normalize_search_text(item.get("locator"))
    if not locator:
        return False, "missing_locator", []
    stopwords = {
        "the", "and", "for", "from", "with", "into", "row", "rows", "column",
        "columns", "page", "pages", "table", "figure", "fig", "section",
        "paragraph", "supplement", "supplementary", "series", "value", "values",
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
    anchor = min(unique_tokens, key=lambda token: source_tokens.count(token))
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
    evidence = [
        {
            "kind": _clean_text(item.get("kind")).casefold(),
            "label": _clean_text(item.get("label")).casefold(),
            "locator": _clean_text(item.get("locator")).casefold(),
        }
        for item in observation.evidence
    ]
    evidence.sort(key=lambda item: json.dumps(item, sort_keys=True, ensure_ascii=False))
    return {
        # A declared ID is an LLM transcription aid, not scientific identity.
        # The same observation can be called "M1-1y" in one overlapping source
        # window and "row-1" in another. Including that arbitrary label here
        # would inflate the manifest and planned row count.
        "descriptor": observation.descriptor.casefold(),
        "dimensions": observation.dimensions,
        "evidence": evidence,
    }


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
        descriptor = _clean_text(item.get("descriptor") or item.get("desc") or item.get("label"))
        dimensions = _normalized_mapping(item.get("dimensions"))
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
                evidence=evidence,
                target_availability=target_availability,
                confidence=confidence,
                risks=risks,
            )
        )

    _assign_stable_ids(observations)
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
    return f"""LOCKED SCHEMA FIELDS:
{json.dumps(fields, ensure_ascii=False)}

DECLARED TARGET FIELDS:
{json.dumps(targets, ensure_ascii=False)}

EXTRACTION INSTRUCTIONS:
{instructions or "(No additional instructions provided)"}

SELECTED ROW DEFINITION:
{row_definition or "Derive one explicit observation definition from the instructions."}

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
8. When target fields are declared, include an observation only when every declared target is source-supported for that same observation identity.
9. Ancillary measurements, expected ages, and conditions with a missing or uncertain declared target remain review candidates and must not enter the extraction manifest.
10. For each declared target, state reported, figure_only, derived, missing, or uncertain in target_availability. Do not omit a declared target key.
