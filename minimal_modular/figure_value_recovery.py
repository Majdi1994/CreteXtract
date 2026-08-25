"""Controlled recovery of numeric targets that are visible only in PDF figures."""

from __future__ import annotations

import json
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple


SYSTEM_PROMPT = """You recover explicitly plotted numeric values from scientific PDF figures.
Use only the supplied PDF. Do not fit profiles, interpolate missing ages, infer hidden points,
or use external knowledge. Return a value only when its series, axis, scale, unit, and point or
bar are legible. Preserve uncertainty by reporting confidence and the figure locator."""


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
{{"recoveries":[{{"observation_id":"exact supplied ID","values":{{"target":number}},
"figure":"Figure label","page":number_or_null,"confidence":0_to_1,
"status":"recovered|unreadable","reason":"short source-based reason"}}]}}

Rules:
1. Return every supplied observation_id exactly once.
2. Recover only the declared target fields.
3. Use null and status unreadable when a numeric value is not legible.
4. Do not calculate Cs or D by fitting chloride profiles.
5. Do not overwrite a nonmissing current value.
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
    for original in rows:
        row = dict(original)
        observation_id = str(row.get("__observation_id") or "")
        recovery = by_id.get(observation_id, {})
        values = recovery.get("values") if isinstance(recovery.get("values"), dict) else {}
        for raw_field, value in values.items():
            field = target_lookup.get(str(raw_field).casefold())
            if not field or value is None or row.get(field) not in (None, "", "Missing"):
                continue
            if not isinstance(value, (int, float)):
                continue
            row[field] = value
            recovered_cells += 1
        if recovery:
            row["__figure_recovery"] = {
                "figure": recovery.get("figure"),
                "page": recovery.get("page"),
                "confidence": recovery.get("confidence"),
                "status": recovery.get("status"),
            }
        output.append(row)
    audit = {
        "mode": "source_reported_figure_recovery",
        "profile_fitting_authorized": False,
        "candidate_observations": len(by_id),
        "recovered_cells": recovered_cells,
        "recoveries": recoveries,
        "raw_response_text": response_text,
    }
    return output, audit
