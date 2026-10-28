"""Read-only scientific review layer for reconstruction artifacts.

The reviewer reports omissions, ambiguities, and configured physical-rule
violations.  It never edits, imputes, rejects, or deletes scientific rows.
"""

from __future__ import annotations

import json
import math
import os
from collections import Counter
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Sequence


@dataclass
class ExpertIssue:
    severity: str
    code: str
    message: str
    row_indices: List[int]
    observation_ids: List[str]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "severity": self.severity,
            "code": self.code,
            "message": self.message,
            "row_indices": self.row_indices,
            "observation_ids": self.observation_ids,
        }


def _missing(value: Any) -> bool:
    if value is None:
        return True
    if isinstance(value, float) and math.isnan(value):
        return True
    return isinstance(value, str) and value.strip().casefold() in {
        "",
        "-",
        "n/a",
        "na",
        "nan",
        "none",
        "null",
        "missing",
        "not reported",
    }


def _numeric(value: Any) -> Optional[float]:
    if _missing(value) or isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


class DurabilityExpert:
    """Schema-driven reviewer with optional versioned domain constraints."""

    def __init__(self, profile: Optional[Dict[str, Any]] = None):
        self.profile = dict(profile or {})

    def review(
        self,
        source_name: str,
        rows: Sequence[Dict[str, Any]],
        observation_specs: Sequence[Dict[str, Any]],
        target_fields: Optional[Sequence[str]] = None,
    ) -> Dict[str, Any]:
        issues: List[ExpertIssue] = []
        expected_ids = [str(spec.get("id") or "").strip() for spec in observation_specs]
        expected_ids = [value for value in expected_ids if value]
        returned_ids = [str(row.get("__observation_id") or "").strip() for row in rows]
        returned_counter = Counter(value for value in returned_ids if value)

        missing_ids = [value for value in expected_ids if returned_counter[value] == 0]
        if missing_ids:
            issues.append(
                ExpertIssue(
                    severity="error",
                    code="MANIFEST_OBSERVATIONS_MISSING",
                    message=f"{len(missing_ids)} of {len(expected_ids)} manifest observations have no reconstructed row.",
                    row_indices=[],
                    observation_ids=missing_ids,
                )
            )

        duplicate_ids = sorted(value for value, count in returned_counter.items() if count > 1)
        if duplicate_ids:
            issues.append(
                ExpertIssue(
                    severity="error",
                    code="OBSERVATION_ID_MULTIPLICITY",
                    message=f"{len(duplicate_ids)} observation identities map to multiple returned rows.",
                    row_indices=[
                        index for index, value in enumerate(returned_ids) if value in set(duplicate_ids)
                    ],
                    observation_ids=duplicate_ids,
                )
            )

        unmapped_rows = [index for index, value in enumerate(returned_ids) if not value]
        if unmapped_rows:
            issues.append(
                ExpertIssue(
                    severity="warning",
                    code="ROWS_WITHOUT_OBSERVATION_ID",
                    message=f"{len(unmapped_rows)} reconstructed rows lack an observation identity.",
                    row_indices=unmapped_rows,
                    observation_ids=[],
                )
            )

        for target in list(target_fields or []):
            missing_rows = [index for index, row in enumerate(rows) if _missing(row.get(target))]
            if missing_rows:
                issues.append(
                    ExpertIssue(
                        severity="warning",
                        code="TARGET_INCOMPLETE",
                        message=f"Target '{target}' is missing in {len(missing_rows)} of {len(rows)} rows.",
                        row_indices=missing_rows,
                        observation_ids=[returned_ids[index] for index in missing_rows if returned_ids[index]],
                    )
                )

        numeric_bounds = self.profile.get("numeric_bounds") or {}
        if isinstance(numeric_bounds, dict):
            for field, bounds in numeric_bounds.items():
                if not isinstance(bounds, dict):
                    continue
                lower = bounds.get("min")
                upper = bounds.get("max")
                violating_rows: List[int] = []
                for index, row in enumerate(rows):
                    value = _numeric(row.get(field))
                    if value is None:
                        continue
                    if lower is not None and value < float(lower):
                        violating_rows.append(index)
                    elif upper is not None and value > float(upper):
                        violating_rows.append(index)
                if violating_rows:
                    issues.append(
                        ExpertIssue(
                            severity=str(bounds.get("severity") or "warning"),
                            code="CONFIGURED_PHYSICAL_BOUND",
                            message=(
                                f"Field '{field}' violates configured bounds "
                                f"[{lower}, {upper}] in {len(violating_rows)} rows."
                            ),
                            row_indices=violating_rows,
                            observation_ids=[
                                returned_ids[index] for index in violating_rows if returned_ids[index]
                            ],
                        )
                    )

        evidence_missing = [
            str(spec.get("id") or "").strip()
            for spec in observation_specs
            if not spec.get("evidence")
        ]
        evidence_missing = [value for value in evidence_missing if value]
        if evidence_missing:
            issues.append(
                ExpertIssue(
                    severity="warning",
                    code="EVIDENCE_LOCATOR_MISSING",
                    message=f"{len(evidence_missing)} manifest observations lack a source locator.",
                    row_indices=[],
                    observation_ids=evidence_missing,
                )
            )

        severity_counts = Counter(issue.severity for issue in issues)
        return {
            "reviewer": "DurabilityExpert",
            "mode": "read_only",
            "profile_name": self.profile.get("name") or "schema-only",
            "profile_version": self.profile.get("version"),
            "source": source_name,
            "summary": {
                "manifest_observations": len(expected_ids),
                "reconstructed_rows": len(rows),
                "error_count": severity_counts.get("error", 0),
                "warning_count": severity_counts.get("warning", 0),
                "review_required": bool(issues),
            },
            "issues": [issue.to_dict() for issue in issues],
            "authority": "report-only; no row mutation, imputation, rejection, or deletion",
        }


def write_expert_report(report: Dict[str, Any], output_path: str) -> None:
    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as handle:
        json.dump(report, handle, indent=2, ensure_ascii=False)
