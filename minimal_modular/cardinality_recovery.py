"""Manifest-to-row reconciliation without silent scientific data deletion."""

from __future__ import annotations

import csv
import json
import os
from dataclasses import dataclass
from typing import Any, Dict, List, Sequence


OBSERVATION_ID_FIELD = "__observation_id"


@dataclass
class CardinalityReconciliation:
    all_rows: List[Dict[str, Any]]
    rows: List[Dict[str, Any]]
    review_rows: List[Dict[str, Any]]
    ledger: List[Dict[str, Any]]
    missing_observation_ids: List[str]
    duplicate_observation_ids: List[str]
    unknown_observation_ids: List[str]
    summary: Dict[str, Any]


def _clean_id(value: Any) -> str:
    return " ".join(str(value or "").strip().split())


def reconcile_manifest_rows(
    rows: Sequence[Dict[str, Any]],
    observation_specs: Sequence[Dict[str, Any]],
    allow_full_positional_mapping: bool = False,
) -> CardinalityReconciliation:
    """Map extracted rows to an explicit observation manifest.

    Only rows with a unique expected observation identity enter ``rows``.
    Ambiguous, duplicate, missing-ID, and unknown-ID rows remain available in
    ``review_rows`` and the audit ledger. Positional assignment is disabled by
    default because an exact count does not prove row identity. An explicit
    opt-in can attach tentative IDs for review, but never certifies controlled
    cardinality.
    """
    expected_ids = [_clean_id(spec.get("id")) for spec in observation_specs if _clean_id(spec.get("id"))]
    expected_set = set(expected_ids)
    materialized_rows = [dict(row) for row in rows]
    supplied_ids = [_clean_id(row.get(OBSERVATION_ID_FIELD)) for row in materialized_rows]
    positional_mapping = bool(
        allow_full_positional_mapping
        and materialized_rows
        and len(materialized_rows) == len(expected_ids)
        and all(not supplied_id for supplied_id in supplied_ids)
    )

    ledger: List[Dict[str, Any]] = []
    by_id: Dict[str, List[int]] = {}
    unknown_ids: List[str] = []

    for index, row in enumerate(materialized_rows):
        observation_id = supplied_ids[index]
        action = "reported_id"
        if positional_mapping:
            observation_id = expected_ids[index]
            row[OBSERVATION_ID_FIELD] = observation_id
            action = "positionally_mapped_unverified_review"
        elif not observation_id:
            action = "missing_observation_id"
        elif observation_id not in expected_set:
            action = "unknown_observation_id"
            unknown_ids.append(observation_id)

        if observation_id:
            by_id.setdefault(observation_id, []).append(index)
        ledger.append(
            {
                "row_index": index,
                "observation_id": observation_id,
                "action": action,
            }
        )

    duplicate_ids = sorted(
        observation_id
        for observation_id, indices in by_id.items()
        if observation_id in expected_set and len(indices) > 1
    )
    for observation_id in duplicate_ids:
        for index in by_id[observation_id]:
            ledger[index]["action"] = "duplicate_observation_id_review"

    matched_ids = set() if positional_mapping else {
        observation_id
        for observation_id in expected_ids
        if len(by_id.get(observation_id, [])) == 1
    }
    missing_ids = [observation_id for observation_id in expected_ids if observation_id not in matched_ids]
    resolved_rows = [
        materialized_rows[by_id[observation_id][0]]
        for observation_id in expected_ids
        if observation_id in matched_ids
    ]
    review_indices = {
        index
        for index, record in enumerate(ledger)
        if record["action"] in {
            "missing_observation_id",
            "unknown_observation_id",
            "duplicate_observation_id_review",
            "positionally_mapped_unverified_review",
        }
    }
    review_rows = [materialized_rows[index] for index in sorted(review_indices)]
    summary = {
        "manifest_rows": len(expected_ids),
        "returned_rows": len(materialized_rows),
        "raw_rows_preserved": len(materialized_rows),
        "resolved_rows": len(resolved_rows),
        "review_rows": len(review_rows),
        "matched_observation_ids": len(matched_ids),
        "missing_observation_ids": len(missing_ids),
        "duplicate_observation_ids": len(duplicate_ids),
        "unknown_observation_ids": len(set(unknown_ids)),
        "rows_without_observation_id": sum(
            1 for record in ledger if record["action"] == "missing_observation_id"
        ),
        "positional_mapping_applied": positional_mapping,
        "identity_verified": not positional_mapping,
        "cardinality_complete": (
            len(resolved_rows) == len(expected_ids)
            and not missing_ids
            and not positional_mapping
        ),
        "ambiguity_free": not review_rows,
        "policy": "export only rows with explicit unique manifest IDs; preserve positional and other ambiguities in review artifacts; recover missing manifest IDs",
    }
    return CardinalityReconciliation(
        all_rows=materialized_rows,
        rows=resolved_rows,
        review_rows=review_rows,
        ledger=ledger,
        missing_observation_ids=missing_ids,
        duplicate_observation_ids=duplicate_ids,
        unknown_observation_ids=sorted(set(unknown_ids)),
        summary=summary,
    )


def write_cardinality_artifacts(
    result: CardinalityReconciliation,
    output_dir: str,
    stem: str,
) -> None:
    os.makedirs(output_dir, exist_ok=True)
    with open(os.path.join(output_dir, f"{stem}_cardinality.json"), "w", encoding="utf-8") as handle:
        json.dump(
            {
                "summary": result.summary,
                "missing_observation_ids": result.missing_observation_ids,
                "duplicate_observation_ids": result.duplicate_observation_ids,
                "unknown_observation_ids": result.unknown_observation_ids,
                "ledger": result.ledger,
                "review_rows": result.review_rows,
            },
            handle,
            indent=2,
            ensure_ascii=False,
        )

    with open(
        os.path.join(output_dir, f"{stem}_cardinality_ledger.csv"),
        "w",
        newline="",
        encoding="utf-8",
    ) as handle:
        writer = csv.DictWriter(handle, fieldnames=["row_index", "observation_id", "action"])
        writer.writeheader()
        writer.writerows(result.ledger)

    if result.review_rows:
        with open(
            os.path.join(output_dir, f"{stem}_cardinality_review_rows.json"),
            "w",
            encoding="utf-8",
        ) as handle:
            json.dump(result.review_rows, handle, indent=2, ensure_ascii=False)
