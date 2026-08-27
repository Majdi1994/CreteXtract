"""Controlled recovery of numeric targets that are visible only in PDF figures."""

from __future__ import annotations

import json
import math
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence, Tuple


SYSTEM_PROMPT = """You recover explicitly plotted numeric values from scientific PDF figures.
Use only the supplied PDF. Do not fit profiles, interpolate missing ages, infer hidden points,
or use external knowledge. Return a value only when its series, axis, scale, unit, and point or
bar are legible. Preserve uncertainty by reporting confidence and the figure locator."""

DIFFUSION_MIN_M2_S = 1e-16
DIFFUSION_MAX_M2_S = 1e-8


def _target_role(field: str) -> Optional[str]:
    normalized = "".join(character for character in str(field).casefold() if character.isalnum())
    if normalized in {"d", "dapp"} or "diffusioncoefficient" in normalized or "diffusivity" in normalized:
        return "d"
    return None


def _normalize_recovered_value(field: str, payload: Any) -> Tuple[Optional[float], Dict[str, Any]]:
    """Normalize source-grounded scientific notation without inferring a multiplier."""
    role = _target_role(field)
    if isinstance(payload, Mapping):
        source_value = payload.get("source_value")
        multiplier = payload.get("source_multiplier")
        source_unit = str(payload.get("source_unit") or "").strip()
        multiplier_evidence = str(payload.get("multiplier_evidence") or "").strip()
        if not isinstance(source_value, (int, float)) or not isinstance(multiplier, (int, float)):
            return None, {"status": "rejected", "reason": "missing_numeric_source_value_or_multiplier"}
        if not source_unit:
            return None, {"status": "rejected", "reason": "missing_source_unit"}
        if not multiplier_evidence and float(multiplier) != 1.0:
            return None, {"status": "rejected", "reason": "missing_multiplier_evidence"}
        if not multiplier_evidence:
            multiplier_evidence = "unity multiplier explicitly supplied; no scale conversion applied"
        normalized = float(source_value) * float(multiplier)
        record = {
            "status": "normalized",
            "source_value": float(source_value),
            "source_multiplier": float(multiplier),
            "source_unit": source_unit,
            "multiplier_evidence": multiplier_evidence,
            "normalized_value": normalized,
        }
    elif isinstance(payload, (int, float)) and math.isfinite(float(payload)):
        normalized = float(payload)
        record = {
            "status": "canonical_numeric",
            "source_value": normalized,
            "source_multiplier": 1.0,
            "source_unit": "canonical_schema_unit",
            "multiplier_evidence": "value already expressed in canonical schema unit",
            "normalized_value": normalized,
        }
    else:
        return None, {"status": "rejected", "reason": "non_numeric_value"}
    if role == "d" and not DIFFUSION_MIN_M2_S <= normalized <= DIFFUSION_MAX_M2_S:
        return None, {
            **record,
            "status": "quarantined",
            "reason": (
                f"canonical diffusion coefficient {normalized:g} m2/s outside "
                f"[{DIFFUSION_MIN_M2_S:g}, {DIFFUSION_MAX_M2_S:g}]"
            ),
        }
    return normalized, record


def _parse_json_object(text: str) -> Dict[str, Any]:
    value = str(text or "").strip()
    if value.startswith("```"):
        value = value[value.find("\n") + 1 :]
        if value.rstrip().endswith("```"):
            value = value.rstrip()[:-3]
    start, end = value.find("{"), value.rfind("}") + 1
    if start < 0 or end <= start:
        raise ValueError("Figure recovery response contains no JSON object")
    parsed = json.loads(value[start:end])
    if not isinstance(parsed, dict):
        raise ValueError("Figure recovery response must be a JSON object")
    return parsed


def build_figure_recovery_prompt(
    observations: Sequence[Dict[str, Any]],
    rows: Sequence[Dict[str, Any]],
    target_fields: Sequence[str],
) -> str:
    candidates = []
    rows_by_id = {str(row.get("__observation_id") or ""): row for row in rows}
    for observation in observations:
        availability = {
            str(key).casefold(): str(value).casefold()
            for key, value in (observation.get("target_availability") or {}).items()
        }
        if not any(availability.get(str(field).casefold()) == "figure_only" for field in target_fields):
            continue
        observation_id = str(observation.get("id") or "")
        candidates.append({
            "observation_id": observation_id,
            "descriptor": observation.get("desc") or observation.get("descriptor"),
            "dimensions": observation.get("dimensions") or {},
            "evidence": observation.get("evidence") or [],
            "current_row": rows_by_id.get(observation_id, {}),
        })
    return """TARGET FIELDS:
{targets}

FIGURE-ONLY OBSERVATIONS:
{candidates}

Return JSON only:
{{"recoveries":[{{"observation_id":"exact supplied ID","values":{{
"target":{{"source_value":number,"source_multiplier":number,
"source_unit":"visible source unit","multiplier_evidence":"visible axis/header text"}}}},
"figure":"Figure label","page":number_or_null,"confidence":0_to_1,
"status":"recovered|unreadable","reason":"short source-based reason"}}]}}

Rules:
1. Return every supplied observation_id exactly once.
2. Recover only the declared target fields.
3. Use null and status unreadable when a numeric value is not legible.
4. Do not calculate Cs or D by fitting chloride profiles.
5. Do not overwrite a nonmissing current value.
6. For every recovered target, preserve the displayed number as source_value and the explicit
   axis, header, or caption scale as source_multiplier. Example: a displayed D value of 3.4
   under an axis labelled x10^-12 m2/s has source_value 3.4 and source_multiplier 1e-12.
7. Set status unreadable when the source unit or multiplier is absent or ambiguous. Never infer
   a scientific-notation multiplier from the magnitude expected for the field.
""".format(
        targets=json.dumps(list(target_fields), ensure_ascii=False),
        candidates=json.dumps(candidates, ensure_ascii=False, default=str),
    )


def recover_figure_only_targets(
    pdf_path: str,
    rows: Sequence[Dict[str, Any]],
    observations: Sequence[Dict[str, Any]],
    target_fields: Sequence[str],
    document_call_fn: Callable[..., Dict[str, Any]],
) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    """Recover figure-only values without mutating supplied rows or fitting data."""
    prompt = build_figure_recovery_prompt(observations, rows, target_fields)
    response = document_call_fn(system_prompt=SYSTEM_PROMPT, user_prompt=prompt, pdf_path=pdf_path)
    response_text = response.get("choices", [{}])[0].get("message", {}).get("content", "")
    parsed = _parse_json_object(response_text)
    recoveries = parsed.get("recoveries") if isinstance(parsed.get("recoveries"), list) else []
    by_id = {
        str(item.get("observation_id") or ""): item
        for item in recoveries
        if isinstance(item, dict)
    }
    target_lookup = {str(field).casefold(): field for field in target_fields}
    output: List[Dict[str, Any]] = []
    recovered_cells = 0
    normalization_records: List[Dict[str, Any]] = []
    for original in rows:
        row = dict(original)
        observation_id = str(row.get("__observation_id") or "")
        recovery = by_id.get(observation_id, {})
        values = recovery.get("values") if isinstance(recovery.get("values"), dict) else {}
        for raw_field, value in values.items():
            field = target_lookup.get(str(raw_field).casefold())
            if not field or value is None or row.get(field) not in (None, "", "Missing"):
                continue
            normalized, normalization = _normalize_recovered_value(field, value)
            normalization_record = {
                "observation_id": observation_id,
                "field": field,
                **normalization,
            }
            normalization_records.append(normalization_record)
            if normalized is None:
                continue
            row[field] = normalized
            target_provenance = row.setdefault("__target_provenance", {})
            target_provenance[field] = "direct_figure_reported"
            recovered_cells += 1
        if recovery:
            row["__figure_recovery"] = {
                "figure": recovery.get("figure"),
                "page": recovery.get("page"),
                "confidence": recovery.get("confidence"),
                "status": recovery.get("status"),
                "normalization": [
                    item for item in normalization_records
                    if item["observation_id"] == observation_id
                ],
            }
        output.append(row)
    audit = {
        "mode": "source_reported_figure_recovery",
        "profile_fitting_authorized": False,
        "candidate_observations": len(by_id),
        "recovered_cells": recovered_cells,
        "recoveries": recoveries,
        "normalization_records": normalization_records,
        "raw_response_text": response_text,
    }
    return output, audit


def recover_figure_only_targets_batched(
    pdf_path: str,
    rows: Sequence[Dict[str, Any]],
    observations: Sequence[Dict[str, Any]],
    target_fields: Sequence[str],
    document_call_fn: Callable[..., Dict[str, Any]],
    batch_size: int = 50,
) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    """Recover large figure workloads in bounded calls and combine their audits."""
    target_names = {str(field).casefold() for field in target_fields}
    candidates = []
    for observation in observations:
        availability = {
            str(key).casefold(): str(value).casefold()
            for key, value in (observation.get("target_availability") or {}).items()
        }
        if any(availability.get(field) == "figure_only" for field in target_names):
            candidates.append(observation)

    size = max(1, int(batch_size))
    current_rows = [dict(row) for row in rows]
    batch_audits: List[Dict[str, Any]] = []
    for start in range(0, len(candidates), size):
        batch = candidates[start:start + size]
        current_rows, batch_audit = recover_figure_only_targets(
            pdf_path=pdf_path,
            rows=current_rows,
            observations=batch,
            target_fields=target_fields,
            document_call_fn=document_call_fn,
        )
        batch_audits.append(batch_audit)

    audit = {
        "mode": "source_reported_figure_recovery_batched",
        "profile_fitting_authorized": False,
        "candidate_observations": len(candidates),
        "batch_size": size,
        "batch_count": len(batch_audits),
        "recovered_cells": sum(int(item.get("recovered_cells") or 0) for item in batch_audits),
        "recoveries": [
            recovery
            for item in batch_audits
            for recovery in (item.get("recoveries") or [])
        ],
        "normalization_records": [
            record
            for item in batch_audits
            for record in (item.get("normalization_records") or [])
        ],
        "batches": batch_audits,
    }
    return current_rows, audit
