"""Deterministic row identity and duplicate-control utilities.

The integrity layer never changes the user-facing schema.  It records row IDs
in a separate ledger, removes only canonical exact duplicates, and preserves
rows that share inputs but contain different responses for scientific review.
"""

from __future__ import annotations

import csv
import hashlib
import json
import math
import os
import re
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from typing import Any, Dict, Iterable, List, Optional, Sequence


_MISSING_STRINGS = {
    "",
    "-",
    "--",
    "—",
    "n/a",
    "na",
    "nan",
    "none",
    "null",
    "missing",
    "not available",
    "not reported",
}

_REFERENCE_FIELDS = {
    "ref",
    "reference",
    "citation",
    "source reference",
    "source_reference",
}

_METADATA_FIELDS = {
    "__source",
    "__url",
    "row_accept_candidate",
}

_NUMERIC_PATTERN = re.compile(r"^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?$")


@dataclass
class RowIntegrityResult:
    rows: List[Dict[str, Any]]
    ledger: List[Dict[str, Any]]
    duplicate_records: List[Dict[str, Any]]
    incomplete_target_records: List[Dict[str, Any]]
    repeated_input_groups: List[Dict[str, Any]]
    summary: Dict[str, Any]


def _normalized_field_name(name: str) -> str:
    return " ".join(str(name).strip().casefold().rstrip(".").split())


def _is_missing(value: Any) -> bool:
    if value is None:
        return True
    if isinstance(value, float) and math.isnan(value):
        return True
    if isinstance(value, str) and value.strip().casefold() in _MISSING_STRINGS:
        return True
    return False


def canonicalize_value(value: Any) -> Any:
    """Return a stable JSON-compatible representation of a cell value."""
    if _is_missing(value):
        return None
    if isinstance(value, bool):
        return value

    numeric_text: Optional[str] = None
    if isinstance(value, (int, float, Decimal)):
        numeric_text = str(value)
    elif isinstance(value, str):
        stripped = value.strip()
        if _NUMERIC_PATTERN.fullmatch(stripped):
            numeric_text = stripped

    if numeric_text is not None:
        try:
            number = Decimal(numeric_text)
            if not number.is_finite():
                return None
            if number == 0:
                return "0"
            return str(number.normalize()).upper()
        except InvalidOperation:
            pass

    return " ".join(str(value).strip().casefold().split())


def _hash_identity(prefix: str, source_key: str, fields: Sequence[str], row: Dict[str, Any]) -> str:
    payload = {
        "source": canonicalize_value(source_key),
        "values": [[field, canonicalize_value(row.get(field))] for field in fields],
    }
    encoded = json.dumps(payload, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
    digest = hashlib.sha256(encoded.encode("utf-8")).hexdigest()[:20]
    return f"{prefix}_{digest}"


def _resolve_fields(requested: Iterable[str], schema_fields: Sequence[str]) -> List[str]:
    by_name = {_normalized_field_name(field): field for field in schema_fields}
    exact_names = {str(field): field for field in schema_fields}
    resolved: List[str] = []
    for field in requested:
        # Preserve case-sensitive distinctions such as exposure temperature
        # ``T`` and exposure duration ``t`` before applying tolerant matching.
        actual = exact_names.get(str(field)) or by_name.get(_normalized_field_name(field))
        if actual and actual not in resolved:
            resolved.append(actual)
    return resolved


def _identity_fields(schema_fields: Sequence[str]) -> List[str]:
    fields: List[str] = []
    for field in schema_fields:
        normalized = _normalized_field_name(field)
        if field in _METADATA_FIELDS or field.startswith("__"):
            continue
        if normalized in _REFERENCE_FIELDS:
            continue
        fields.append(field)
    return fields


def resolve_input_fields(
    schema_fields: Sequence[str], configured_fields: Optional[Sequence[str]] = None
) -> List[str]:
    """Resolve canonical input fields without using any ground-truth values."""
    if configured_fields:
        resolved = _resolve_fields(configured_fields, schema_fields)
        if resolved:
            return resolved

    env_fields = [
        field.strip()
        for field in os.environ.get("CANONICAL_INPUT_FIELDS", "").split(",")
        if field.strip()
    ]
    if env_fields:
        resolved = _resolve_fields(env_fields, schema_fields)
        if resolved:
            return resolved

    # Without declared column roles, the safe default makes the input identity
    # equal to the full row identity.  Exact duplicate removal still operates,
    # while response-specific conflict logic remains disabled.
    return _identity_fields(schema_fields)


def resolve_target_fields(
    schema_fields: Sequence[str], configured_fields: Optional[Sequence[str]] = None
) -> List[str]:
    """Resolve declared response fields without inferring a scientific domain."""
    if configured_fields:
        return _resolve_fields(configured_fields, schema_fields)

    env_fields = [
        field.strip()
        for field in os.environ.get("CANONICAL_TARGET_FIELDS", "").split(",")
        if field.strip()
    ]
    return _resolve_fields(env_fields, schema_fields) if env_fields else []


def scan_rows(
    rows: Sequence[Dict[str, Any]],
    schema_fields: Sequence[str],
    source_hint: Optional[str] = None,
    input_fields: Optional[Sequence[str]] = None,
    target_fields: Optional[Sequence[str]] = None,
    require_complete_targets: bool = False,
) -> RowIntegrityResult:
    """Remove exact duplicates and report repeated canonical input groups.

    Raw extraction scans preserve incomplete configured target sets and report
    them.  A validated export can set ``require_complete_targets`` to move
    incomplete rows into the audit ledger instead of clean output.
    """
    row_fields = _identity_fields(schema_fields)
    resolved_input_fields = resolve_input_fields(schema_fields, input_fields)
    resolved_target_fields = resolve_target_fields(schema_fields, target_fields)

    kept_rows: List[Dict[str, Any]] = []
    ledger: List[Dict[str, Any]] = []
    duplicate_records: List[Dict[str, Any]] = []
    incomplete_target_records: List[Dict[str, Any]] = []
    first_by_row_id: Dict[str, int] = {}
    input_groups: Dict[str, List[Dict[str, Any]]] = {}

    for original_index, original_row in enumerate(rows):
        row = dict(original_row)
        source_key = str(row.get("__source") or source_hint or "unknown-source")
        canonical_row_id = _hash_identity("row", source_key, row_fields, row)
        canonical_input_id = _hash_identity("input", source_key, resolved_input_fields, row)
        missing_targets = [field for field in resolved_target_fields if _is_missing(row.get(field))]
        target_status = (
            "complete"
            if resolved_target_fields and not missing_targets
            else "incomplete"
            if resolved_target_fields
            else "not_applicable"
        )

        if require_complete_targets and missing_targets:
            record = {
                "original_index": original_index,
                "action": "quarantined_incomplete_targets",
                "canonical_row_id": canonical_row_id,
                "canonical_input_id": canonical_input_id,
                "source": source_key,
                "target_status": target_status,
                "missing_targets": ";".join(missing_targets),
            }
            ledger.append(record)
            incomplete_target_records.append(record)
            continue

        duplicate_of = first_by_row_id.get(canonical_row_id)
        if duplicate_of is not None:
            record = {
                "original_index": original_index,
                "action": "removed_exact_duplicate",
                "canonical_row_id": canonical_row_id,
                "canonical_input_id": canonical_input_id,
                "duplicate_of_kept_index": duplicate_of,
                "source": source_key,
                "target_status": target_status,
                "missing_targets": ";".join(missing_targets),
            }
            ledger.append(record)
            duplicate_records.append(record)
            continue

        kept_index = len(kept_rows)
        first_by_row_id[canonical_row_id] = kept_index
        kept_rows.append(row)
        ledger_record = {
            "original_index": original_index,
            "kept_index": kept_index,
            "action": "kept",
            "canonical_row_id": canonical_row_id,
            "canonical_input_id": canonical_input_id,
            "source": source_key,
            "target_status": target_status,
            "missing_targets": ";".join(missing_targets),
        }
        ledger.append(ledger_record)
        input_groups.setdefault(canonical_input_id, []).append(ledger_record)

    repeated_input_groups: List[Dict[str, Any]] = []
    for canonical_input_id, group in input_groups.items():
        if len(group) < 2:
            continue
        row_ids = sorted({item["canonical_row_id"] for item in group})
        if len(row_ids) < 2:
            continue
        repeated_input_groups.append(
            {
                "canonical_input_id": canonical_input_id,
                "status": "review_same_inputs_different_rows",
                "kept_indices": [item["kept_index"] for item in group],
                "canonical_row_ids": row_ids,
                "source": group[0]["source"],
            }
        )

    complete_target_rows = None
    rows_missing_required_targets = None
    target_completeness_pct = None
    if resolved_target_fields:
        complete_target_rows = sum(
            1
            for row in kept_rows
            if all(not _is_missing(row.get(field)) for field in resolved_target_fields)
        )
        rows_missing_required_targets = len(kept_rows) - complete_target_rows
        target_completeness_pct = (
            round(100.0 * complete_target_rows / len(kept_rows), 2) if kept_rows else 100.0
        )

    summary = {
        "rows_before": len(rows),
        "rows_after": len(kept_rows),
        "exact_duplicates_removed": len(duplicate_records),
        "incomplete_target_rows_quarantined": len(incomplete_target_records),
        "repeated_input_groups_for_review": len(repeated_input_groups),
        "canonical_row_fields": row_fields,
        "canonical_input_fields": resolved_input_fields,
        "canonical_target_fields": resolved_target_fields,
        "complete_target_rows": complete_target_rows,
        "rows_missing_required_targets": rows_missing_required_targets,
        "target_completeness_pct": target_completeness_pct,
        "require_complete_targets": require_complete_targets,
        "policy": "remove exact canonical rows; preserve same-input rows with different values for review",
    }
    return RowIntegrityResult(
        rows=kept_rows,
        ledger=ledger,
        duplicate_records=duplicate_records,
        incomplete_target_records=incomplete_target_records,
        repeated_input_groups=repeated_input_groups,
        summary=summary,
    )


def write_integrity_artifacts(result: RowIntegrityResult, output_dir: str, stem: str = "row_integrity") -> None:
    """Write a traceable audit without adding columns to the extracted schema."""
    os.makedirs(output_dir, exist_ok=True)
    report_path = os.path.join(output_dir, f"{stem}_report.json")
    with open(report_path, "w", encoding="utf-8") as handle:
        json.dump(
            {
                "summary": result.summary,
                "duplicates": result.duplicate_records,
                "incomplete_target_rows": result.incomplete_target_records,
                "repeated_input_groups": result.repeated_input_groups,
            },
            handle,
            indent=2,
            ensure_ascii=False,
        )

    ledger_path = os.path.join(output_dir, f"{stem}_ledger.csv")
    ledger_fields = [
        "original_index",
        "kept_index",
        "action",
        "canonical_row_id",
        "canonical_input_id",
        "duplicate_of_kept_index",
        "source",
        "target_status",
        "missing_targets",
    ]
    with open(ledger_path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=ledger_fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(result.ledger)
