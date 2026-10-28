"""Deterministic, observation-level routing for heterogeneous scientific evidence.

The router is deliberately read-only.  It does not extract, estimate, digitize,
fit, impute, reject, or mutate a scientific value.  It decides which *existing*
stage is allowed to inspect each still-missing target cell and writes a sidecar
audit.  This keeps the locked user schema and the established extraction stages
unchanged while preventing complete table/text observations from being sent to
expensive figure processing.

Routing authority is limited to source-grounded manifest evidence, declared
target availability, the explicit extraction mode, and the actual completeness
of the extracted row.  Ground-truth data is never an input.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

from missing_utils import is_missing


ROUTER_SCHEMA_VERSION = "evidence-router-v1"

ROUTE_SUPPLEMENTARY_REPORTED = "supplementary_reported"
ROUTE_AWAITING_SUPPLEMENTARY = "awaiting_supplementary_file"
ROUTE_TABLE_REPORTED = "table_reported"
ROUTE_TEXT_REPORTED = "text_reported"
ROUTE_DIRECT_FIGURE = "direct_figure_reported"
ROUTE_PROFILE_RECONSTRUCTION = "profile_reconstructed"
ROUTE_UNRESOLVED = "unresolved_missing"

_SUPPLEMENTARY_KINDS = {
    "supplement",
    "supplementary",
    "supplementary data",
    "supplementary file",
    "supporting information",
    "supporting data",
}
_TABLE_KINDS = {"table", "tabular", "spreadsheet", "dataset"}
_TEXT_KINDS = {"text", "main text", "paragraph", "results", "methods"}
_FIGURE_KINDS = {"figure", "fig", "graph", "plot", "chart", "panel"}

_DOI_RE = re.compile(r"\b10\.\d{4,9}/[-._;()/:A-Z0-9]+", re.I)
_URL_RE = re.compile(r"https?://[^\s<>\]\[\"']+", re.I)
_FILE_RE = re.compile(
    r"\b[^\s<>\]\[\"']+\.(?:xlsx?|csv|tsv|zip|rar|7z|txt|dat|json|xml)\b",
    re.I,
)
_SUPPLEMENTARY_RE = re.compile(
    r"supplement(?:ary|al)?(?:\s+(?:data|file|material|information|table|figure))?"
    r"|supporting\s+(?:data|file|material|information)"
    r"|data\s+availability",
    re.I,
)


def _clean(value: Any) -> str:
    return " ".join(str(value or "").strip().split())


def _normalized(value: Any) -> str:
    return _clean(value).casefold().replace("-", "_")


def _evidence_kind(item: Any) -> str:
    if not isinstance(item, Mapping):
        return ""
    return _clean(item.get("kind") or item.get("type")).casefold()


def _target_availability(spec: Mapping[str, Any]) -> Dict[str, str]:
    return {
        _clean(key).casefold(): _clean(value).casefold().replace("-", "_")
        for key, value in (spec.get("target_availability") or {}).items()
        if _clean(key)
    }


def _source_locators(spec: Mapping[str, Any]) -> List[Dict[str, Any]]:
    locators: List[Dict[str, Any]] = []
    for item in spec.get("evidence") or []:
        if not isinstance(item, Mapping):
            continue
        locators.append(
            {
                "kind": _clean(item.get("kind") or item.get("type") or "unspecified"),
                "label": _clean(item.get("label")),
                "locator": _clean(item.get("locator") or item.get("location")),
                "source_verified": bool(item.get("source_verified")),
            }
        )
    return locators


def _provenance_route(
    row: Optional[Mapping[str, Any]],
    kinds: Sequence[str],
    availability: str,
    target: Optional[str] = None,
) -> str:
    target_provenance = (row or {}).get("__target_provenance")
    provenance = ""
    if isinstance(target_provenance, Mapping) and target is not None:
        for field, value in target_provenance.items():
            if _normalized(field) == _normalized(target):
                provenance = _normalized(value)
                break
    if not provenance:
        provenance = _normalized((row or {}).get("__provenance_class"))
    if provenance in {"external_supplement", "supplementary_reported"}:
        return ROUTE_SUPPLEMENTARY_REPORTED
    if provenance in {"direct_table", "table_reported"}:
        return ROUTE_TABLE_REPORTED
    if provenance in {"direct_text", "text_reported"}:
        return ROUTE_TEXT_REPORTED
    if provenance in {"figure_reported", "direct_figure_reported"}:
        return ROUTE_DIRECT_FIGURE
    if provenance in {"profile_reconstructed", "derived_profile"}:
        return ROUTE_PROFILE_RECONSTRUCTION

    kind_set = set(kinds)
    if kind_set & _SUPPLEMENTARY_KINDS:
        return ROUTE_SUPPLEMENTARY_REPORTED
    if kind_set & _TABLE_KINDS:
        return ROUTE_TABLE_REPORTED
    if kind_set & _TEXT_KINDS:
        return ROUTE_TEXT_REPORTED
    if availability == "derived":
        return ROUTE_PROFILE_RECONSTRUCTION
    if kind_set & _FIGURE_KINDS or availability == "figure_only":
        return ROUTE_DIRECT_FIGURE
    return ROUTE_UNRESOLVED


def discover_supplementary_sources(source_text: str) -> List[Dict[str, Any]]:
    """Return only supplementary references explicitly present in source text.

    The function performs no network lookup.  DOI, URL, and filename values are
    copied from a bounded source excerpt, so an absent link remains absent
    rather than being guessed from bibliographic metadata.
    """
    text = str(source_text or "")
    discoveries: List[Dict[str, Any]] = []
    seen = set()
    for match in _SUPPLEMENTARY_RE.finditer(text):
        start = max(0, match.start() - 350)
        end = min(len(text), match.end() + 500)
        excerpt = _clean(text[start:end])
        if not excerpt:
            continue
        dois = [value.rstrip(".,;:)") for value in _DOI_RE.findall(excerpt)]
        urls = [value.rstrip(".,;:)") for value in _URL_RE.findall(excerpt)]
        raw_files = [value.rstrip(".,;:)") for value in _FILE_RE.findall(excerpt)]
        files = [re.split(r"[/\\]", value)[-1] for value in raw_files]
        # A generic adjective or an unlinked phrase such as "supplementary
        # cementing materials" is not a retrievable source.  Only references
        # that give the user a DOI, URL, or filename are actionable.
        if not (dois or urls or files):
            continue
        payload = {
            "mention": _clean(match.group(0)),
            "doi": dois[0] if dois else None,
            "url": urls[0] if urls else None,
            "filename": files[0] if files else None,
            "source_excerpt": excerpt[:900],
            "source_verified": True,
            "actionable_reference": True,
        }
        identity = payload["doi"] or payload["url"] or payload["filename"] or excerpt.casefold()
        digest = hashlib.sha256(str(identity).encode("utf-8")).hexdigest()[:20]
        if digest in seen:
            continue
        seen.add(digest)
        payload["reference_id"] = f"supp_{digest}"
        discoveries.append(payload)
    return discoveries


def _unique_rows_by_observation(
    rows: Sequence[Mapping[str, Any]],
) -> Tuple[Dict[str, Tuple[int, Mapping[str, Any]]], Dict[str, List[int]]]:
    indices: Dict[str, List[int]] = {}
    for index, row in enumerate(rows):
        observation_id = _clean(row.get("__observation_id"))
        if observation_id:
            indices.setdefault(observation_id, []).append(index)
    unique = {
        observation_id: (positions[0], rows[positions[0]])
        for observation_id, positions in indices.items()
        if len(positions) == 1
    }
    ambiguous = {
        observation_id: positions
        for observation_id, positions in indices.items()
        if len(positions) > 1
    }
    return unique, ambiguous


def enforce_primary_route_boundaries(
    *,
    rows: Sequence[Mapping[str, Any]],
    observation_specs: Sequence[Mapping[str, Any]],
    target_fields: Sequence[str],
    extraction_mode: str,
) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    """Clear targets populated before their authorized recovery stage.

    In evidence-routed mode, ``figure_only`` and ``derived`` are routing
    declarations rather than permission for the primary text extraction call
    to populate a target. Direct-figure and profile values become admissible
    only after their deterministic recovery stages attach target-specific
    provenance. The rejected value remains in this reversible audit.
    """
    output = [dict(row) for row in rows]
    audit: Dict[str, Any] = {
        "mode": _normalized(extraction_mode),
        "policy": (
            "figure_only and derived targets require target-specific recovery provenance"
        ),
        "rejected_cells": [],
    }
    if _normalized(extraction_mode) != "evidence_routed":
        audit["applied"] = False
        audit["rejected_cell_count"] = 0
        return output, audit

    specs = {
        _clean(spec.get("id")): spec
        for spec in observation_specs
        if _clean(spec.get("id"))
    }
    for row_index, row in enumerate(output):
        observation_id = _clean(row.get("__observation_id"))
        spec = specs.get(observation_id)
        if not spec:
            continue
        availability = _target_availability(spec)
        provenance = row.get("__target_provenance")
        provenance = dict(provenance) if isinstance(provenance, Mapping) else {}
        for target in target_fields:
            status = availability.get(_clean(target).casefold(), "")
            if status not in {"figure_only", "derived", "missing", "uncertain"}:
                continue
            if is_missing(row.get(target)):
                continue
            declared_provenance = ""
            for field, value in provenance.items():
                if _normalized(field) == _normalized(target):
                    declared_provenance = _normalized(value)
                    break
            # This function executes before either deterministic recovery
            # stage. Target-specific provenance present at this point came
            # from the primary LLM response and cannot prove that a recovery
            # stage ran, so it must not bypass the boundary.
            audit["rejected_cells"].append(
                {
                    "row_index": row_index,
                    "observation_id": observation_id,
                    "target": target,
                    "manifest_availability": status,
                    "rejected_value": row.get(target),
                    "declared_target_provenance": declared_provenance or None,
                    "reason": "target was populated before its authorized evidence route completed",
                }
            )
            row[target] = None
            for field in list(provenance):
                if _normalized(field) == _normalized(target):
                    provenance.pop(field, None)
        if provenance:
            row["__target_provenance"] = provenance
        else:
            row.pop("__target_provenance", None)

    audit["applied"] = True
    audit["rejected_cell_count"] = len(audit["rejected_cells"])
    return output, audit


def _missing_target_decision(
    *,
    availability: str,
    kinds: Sequence[str],
    extraction_mode: str,
    has_unique_row: bool,
    has_supplementary_reference: bool,
) -> Tuple[str, str, str, bool]:
    """Return route, status, reason, and whether an expensive stage is allowed."""
    if not has_unique_row:
        return (
            ROUTE_UNRESOLVED,
            "review",
            "no unique extracted row is available for safe target attachment",
            False,
        )
    kind_set = set(kinds)
    if kind_set & _SUPPLEMENTARY_KINDS:
        reason = (
            "manifest links this observation to a supplementary source; upload is required"
            if has_supplementary_reference
            else "manifest links this observation to supplementary evidence but no actionable link was found"
        )
        return ROUTE_AWAITING_SUPPLEMENTARY, "waiting_for_user", reason, False
    if availability == "figure_only" or (
        kind_set & _FIGURE_KINDS and availability not in {"derived", "missing", "uncertain"}
    ):
        return (
            ROUTE_DIRECT_FIGURE,
            "queued",
            "target remains missing and is explicitly reported only in a figure",
            True,
        )
    if availability == "derived":
        if extraction_mode in {"profile_reconstruction", "evidence_routed"}:
            return (
                ROUTE_PROFILE_RECONSTRUCTION,
                "queued",
                "target remains missing and deterministic profile reconstruction is authorized",
                True,
            )
        return (
            ROUTE_UNRESOLVED,
            "review",
            "derived target is not permitted in source-reported extraction mode",
            False,
        )
    if availability == "reported" and kind_set & (_TABLE_KINDS | _TEXT_KINDS):
        return (
            ROUTE_UNRESOLVED,
            "review",
            "source-reported table/text target was not recovered by the primary extraction",
            False,
        )
    if availability in {"missing", "uncertain"}:
        return (
            ROUTE_UNRESOLVED,
            "review",
            f"manifest declares target availability as {availability}",
            False,
        )
    return (
        ROUTE_UNRESOLVED,
        "review",
        "target is missing without sufficient source-grounded routing authority",
        False,
    )


def build_evidence_routing_plan(
    *,
    source_name: str,
    source_text: str,
    observation_specs: Sequence[Mapping[str, Any]],
    rows: Sequence[Mapping[str, Any]],
    target_fields: Sequence[str],
    extraction_mode: str = "source_reported",
    phase: str = "pre_recovery",
) -> Dict[str, Any]:
    """Build a deterministic per-target routing plan without mutating rows."""
    specs = [dict(spec) for spec in observation_specs]
    materialized_rows = [dict(row) for row in rows]
    targets = [_clean(field) for field in target_fields if _clean(field)]
    supplementary_sources = discover_supplementary_sources(source_text)
    unique_rows, ambiguous_rows = _unique_rows_by_observation(materialized_rows)

    direct_figure_ids: List[str] = []
    profile_ids: List[str] = []
    supplementary_ids: List[str] = []
    unresolved_ids: List[str] = []
    decisions: List[Dict[str, Any]] = []
    legacy_figure_ids = set()
    legacy_profile_ids = set()

    for spec in specs:
        observation_id = _clean(spec.get("id"))
        if not observation_id:
            continue
        availability = _target_availability(spec)
        locators = _source_locators(spec)
        kinds = [_evidence_kind(item) for item in (spec.get("evidence") or [])]
        kinds = [kind for kind in kinds if kind]
        if any(value == "figure_only" for value in availability.values()):
            legacy_figure_ids.add(observation_id)
        if any(value == "derived" for value in availability.values()):
            legacy_profile_ids.add(observation_id)

        unique_row = unique_rows.get(observation_id)
        row_index = unique_row[0] if unique_row else None
        row = unique_row[1] if unique_row else None
        target_routes: Dict[str, Dict[str, Any]] = {}
        observation_queue = set()

        for target in targets:
            availability_status = availability.get(target.casefold(), "")
            complete = row is not None and not is_missing(row.get(target))
            if complete:
                route = _provenance_route(row, kinds, availability_status, target)
                status = "complete" if route != ROUTE_UNRESOLVED else "review"
                reason = (
                    "target is already nonmissing after primary extraction"
                    if route != ROUTE_UNRESOLVED
                    else "target is nonmissing but its provenance class is unresolved"
                )
                requires_processing = False
            else:
                route, status, reason, requires_processing = _missing_target_decision(
                    availability=availability_status,
                    kinds=kinds,
                    extraction_mode=_normalized(extraction_mode),
                    has_unique_row=row is not None,
                    has_supplementary_reference=bool(supplementary_sources),
                )

            target_routes[target] = {
                "route": route,
                "status": status,
                "reason": reason,
                "availability": availability_status or None,
                "value_complete": bool(complete),
                "requires_processing": bool(requires_processing),
            }
            if not complete:
                observation_queue.add(route)

        if ROUTE_AWAITING_SUPPLEMENTARY in observation_queue:
            supplementary_ids.append(observation_id)
        if ROUTE_DIRECT_FIGURE in observation_queue:
            direct_figure_ids.append(observation_id)
        if ROUTE_PROFILE_RECONSTRUCTION in observation_queue:
            profile_ids.append(observation_id)
        if ROUTE_UNRESOLVED in observation_queue:
            unresolved_ids.append(observation_id)

        all_complete = bool(targets) and all(
            item["value_complete"] for item in target_routes.values()
        )
        route_set = sorted({item["route"] for item in target_routes.values()})
        decisions.append(
            {
                "observation_id": observation_id,
                "descriptor": spec.get("desc") or spec.get("descriptor") or "",
                "row_index": row_index,
                "row_identity_status": (
                    "ambiguous"
                    if observation_id in ambiguous_rows
                    else "unique"
                    if row is not None
                    else "missing"
                ),
                "all_targets_complete": all_complete,
                "observation_route": route_set[0] if len(route_set) == 1 else "mixed",
                "target_routes": target_routes,
                "source_locators": locators,
            }
        )

    def _deduplicate(values: Sequence[str]) -> List[str]:
        return list(dict.fromkeys(value for value in values if value))

    direct_figure_ids = _deduplicate(direct_figure_ids)
    profile_ids = _deduplicate(profile_ids)
    supplementary_ids = _deduplicate(supplementary_ids)
    unresolved_ids = _deduplicate(unresolved_ids)
    complete_observations = sum(1 for item in decisions if item["all_targets_complete"])
    table_text_complete = sum(
        1
        for item in decisions
        if item["all_targets_complete"]
        and all(
            route["route"] in {ROUTE_TABLE_REPORTED, ROUTE_TEXT_REPORTED}
            for route in item["target_routes"].values()
        )
    )
    figure_processing_skipped = not direct_figure_ids and not profile_ids
    if not figure_processing_skipped:
        figure_skip_reason = None
    elif decisions and complete_observations == len(decisions):
        figure_skip_reason = "all_declared_targets_complete"
    elif supplementary_ids:
        figure_skip_reason = "supplementary_file_required"
    else:
        figure_skip_reason = "no_source_grounded_figure_route"
    plan = {
        "schema_version": ROUTER_SCHEMA_VERSION,
        "phase": _clean(phase) or "pre_recovery",
        "source": source_name,
        "authority": (
            "routing only; no extraction, estimation, digitization, fitting, imputation, "
            "rejection, row deletion, or ground-truth access"
        ),
        "extraction_mode": _normalized(extraction_mode),
        "target_fields": targets,
        "summary": {
            "manifest_observations": len(specs),
            "routed_observations": len(decisions),
            "all_targets_complete_observations": complete_observations,
            "table_text_complete_observations": table_text_complete,
            "awaiting_supplementary_observations": len(supplementary_ids),
            "direct_figure_candidate_observations": len(direct_figure_ids),
            "profile_reconstruction_candidate_observations": len(profile_ids),
            "unresolved_observations": len(unresolved_ids),
            "ambiguous_row_identity_observations": len(ambiguous_rows),
            "supplementary_references_found": len(supplementary_sources),
            "legacy_figure_candidates": len(legacy_figure_ids),
            "legacy_profile_candidates": len(legacy_profile_ids),
            "avoided_direct_figure_candidates": len(
                legacy_figure_ids - set(direct_figure_ids)
            ),
            "avoided_profile_reconstruction_candidates": len(
                legacy_profile_ids - set(profile_ids)
            ),
            "figure_processing_skipped": figure_processing_skipped,
            "figure_processing_skip_reason": figure_skip_reason,
        },
        "queues": {
            "awaiting_supplementary_observation_ids": supplementary_ids,
            "direct_figure_observation_ids": direct_figure_ids,
            "profile_reconstruction_observation_ids": profile_ids,
            "unresolved_observation_ids": unresolved_ids,
        },
        "supplementary_sources": supplementary_sources,
        "decisions": decisions,
    }
    return plan


def select_routed_observations(
    observation_specs: Sequence[Mapping[str, Any]],
    routing_plan: Mapping[str, Any],
    queue_name: str,
) -> List[Dict[str, Any]]:
    """Select manifest observations in manifest order for a named route queue."""
    ids = set((routing_plan.get("queues") or {}).get(queue_name) or [])
    return [dict(spec) for spec in observation_specs if _clean(spec.get("id")) in ids]


def write_evidence_routing_artifacts(
    plan: Mapping[str, Any], output_dir: str, stem: str
) -> Dict[str, str]:
    """Write reversible JSON sidecars without changing extracted rows."""
    os.makedirs(output_dir, exist_ok=True)
    routing_path = os.path.join(output_dir, f"{stem}_evidence_routing.json")
    supplementary_path = os.path.join(output_dir, f"{stem}_supplementary_sources.json")
    with open(routing_path, "w", encoding="utf-8") as handle:
        json.dump(dict(plan), handle, indent=2, ensure_ascii=False)
    with open(supplementary_path, "w", encoding="utf-8") as handle:
        json.dump(
            {
                "schema_version": ROUTER_SCHEMA_VERSION,
                "source": plan.get("source"),
                "references": list(plan.get("supplementary_sources") or []),
                "policy": "report exact source references only; never guess a DOI, URL, or filename",
            },
            handle,
            indent=2,
            ensure_ascii=False,
        )
    return {"routing": routing_path, "supplementary": supplementary_path}
