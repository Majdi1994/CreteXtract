"""
Source Grounding Module

Validates extracted data by checking if values exist in source PDFs.
Integrates unified_space.py and hallucination_detection.py into the main validation pipeline.
"""
import os
import json
import math
import re
from collections import Counter
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, asdict, field

from .unified_space import UnifiedCoordinateSpace, CoordinatePoint
from .hallucination_detection import detect_cell_hallucination, HallucinationResult


@dataclass
class CellGroundingResult:
    """Grounding result for a single cell."""
    row: int
    column: str
    value: Any
    found_in_pdf: bool
    page: Optional[int]
    hallucination_probability: float
    reason: str
    grounding_status: str = "unresolved"
    evidence_type: str = "none"
    literal_match: bool = False
    provenance_complete: bool = False
    transformation: Optional[str] = None
    direct_value_candidates: List[str] = field(default_factory=list)
    operand_evidence: Dict[str, Any] = field(default_factory=dict)


@dataclass
class SourceGroundingReport:
    """Complete source grounding report."""
    grounding_score: float
    cells_checked: int
    cells_found: int
    cells_not_found: int
    per_cell: List[CellGroundingResult]
    literal_match_score: float = 0.0
    provenance_completeness_score: float = 0.0
    cells_direct: int = 0
    cells_transformed: int = 0
    cells_contextual: int = 0
    cells_unresolved: int = 0
    literal_cells_not_found: int = 0
    status_counts: Dict[str, int] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "grounding_score": self.grounding_score,
            "cells_checked": self.cells_checked,
            "cells_found": self.cells_found,
            "cells_not_found": self.cells_not_found,
            "literal_match_score": self.literal_match_score,
            "provenance_completeness_score": self.provenance_completeness_score,
            "cells_direct": self.cells_direct,
            "cells_transformed": self.cells_transformed,
            "cells_contextual": self.cells_contextual,
            "cells_unresolved": self.cells_unresolved,
            "literal_cells_not_found": self.literal_cells_not_found,
            "status_counts": self.status_counts,
            "per_cell": [asdict(c) for c in self.per_cell]
        }


_REFERENCE_COLUMNS = {"ref", "ref.", "reference", "citation", "source"}
_TOKEN_RE = re.compile(r"[A-Za-z][A-Za-z'\-]+|\d{4}")


def _source_text(unified_space: UnifiedCoordinateSpace) -> str:
    return " ".join(point.text for point in unified_space.all_words).lower()


def _meaningful_reference_tokens(value: Any) -> List[str]:
    return [
        token.lower()
        for token in _TOKEN_RE.findall(str(value))
        if len(token) >= 3 or token.isdigit()
    ]


def _scientific_scale_match(
    value: Any,
    unified_space: UnifiedCoordinateSpace,
) -> Optional[str]:
    """Recognize a source-reported mantissa normalized to scientific notation."""
    try:
        numeric = float(str(value).strip())
    except (TypeError, ValueError):
        return None
    if numeric == 0 or not math.isfinite(numeric) or 1e-6 <= abs(numeric) < 1e6:
        return None

    decade = int(math.floor(math.log10(abs(numeric))))
    engineering_exponent = int(math.floor(decade / 3) * 3)
    candidate_exponents = {decade, engineering_exponent}
    # Scientific tables frequently display transport coefficients with a fixed
    # 10^-12 multiplier even when the normalized value crosses a decade.
    if abs(numeric) < 1e-6:
        candidate_exponents.add(-12)

    for exponent in sorted(candidate_exponents):
        mantissa = numeric / (10 ** exponent)
        candidates = {
            f"{mantissa:g}",
            f"{mantissa:.1f}",
            f"{mantissa:.2f}",
        }
        for candidate in candidates:
            # Avoid accepting ubiquitous isolated digits as transformation proof.
            if re.fullmatch(r"[0-4]", candidate):
                continue
            if unified_space.find_value_in_pdf(candidate, fuzzy=True) is not None:
                return f"scientific scale normalization ({candidate} x 10^{exponent})"
    return None


def _category_code_match(value: Any, description: str, source_text: str) -> Optional[str]:
    """Match a numeric category to a label explicitly declared in the schema."""
    value_text = str(value).strip()
    if not value_text or not description:
        return None
    try:
        code = str(int(float(value_text)))
    except (TypeError, ValueError):
        return None

    # Supports descriptions such as "0 for splash, 1 for tidal" while requiring
    # the corresponding human-readable label to occur in the source.
    pattern = re.compile(
        rf"(?:^|[,(;]\s*){re.escape(code)}\s+(?:=|means?|for)\s+"
        r"([A-Za-z][A-Za-z\-/ ]{1,40}?)(?=\s*[,;.)]|\s+\d+\s+(?:=|means?|for)|$)",
        re.IGNORECASE,
    )
    match = pattern.search(description)
    if not match:
        return None
    label_words = [w.lower() for w in re.findall(r"[A-Za-z]{3,}", match.group(1))]
    for label in label_words:
        if label in source_text:
            return f"schema-declared category code ({code}={label})"
    return None


def _has_row_evidence(row: Dict[str, Any]) -> bool:
    evidence_ids = row.get("__evidence_ids")
    provenance_class = str(row.get("__provenance_class") or "").strip()
    return bool(evidence_ids) and bool(provenance_class)


_DIRECT_RATIO_COLUMNS = {
    "w/b",
    "w_b",
    "wb",
    "water/binder",
    "water_binder_ratio",
    "water-to-binder ratio",
}
_DIRECT_RATIO_LABEL_RE = re.compile(
    r"(?:water\s*(?:(?:-|/)?\s*to\s*(?:-|/)?|/|-)\s*"
    r"(?:binder|cementitious(?:\s+materials?)?)"
    r"(?:\s+ratio)?|w\s*/\s*b)"
    r"[^0-9]{0,80}"
    r"(0?\.\d{2,8}(?:(?:\s+|[,;]\s*)0?\.\d{2,8}){0,23})",
    re.IGNORECASE,
)
_DECIMAL_RE = re.compile(r"(?<![\d.])0?\.\d{2,8}(?![\d.])")


def _direct_reported_numeric_candidates(column: str, source_text: str) -> List[str]:
    """Return numeric values explicitly printed after a direct ratio label.

    This is intentionally conservative.  It only activates for recognized
    water/binder field names and requires an explicit source label followed by
    a compact run of decimal values, as occurs in a table header or row.
    """
    if column.strip().casefold() not in _DIRECT_RATIO_COLUMNS:
        return []
    candidates: List[str] = []
    for match in _DIRECT_RATIO_LABEL_RE.finditer(source_text or ""):
        for value in _DECIMAL_RE.findall(match.group(1)):
            normalized = value.lstrip("0") or "0"
            if normalized.startswith("."):
                normalized = "0" + normalized
            if normalized not in candidates:
                candidates.append(normalized)
    return candidates


def _numeric_matches_any(value: Any, candidates: List[str]) -> bool:
    try:
        numeric = float(str(value).strip().replace(",", "."))
    except (TypeError, ValueError):
        return False
    for candidate in candidates:
        try:
            if math.isclose(numeric, float(candidate), rel_tol=1e-9, abs_tol=1e-12):
                return True
        except (TypeError, ValueError):
            continue
    return False


def _operand_evidence_for_column(row: Dict[str, Any], column: str) -> Dict[str, Any]:
    """Read optional operand-level provenance without requiring it from legacy rows."""
    evidence = row.get("__operand_evidence")
    if not isinstance(evidence, dict):
        return {}
    if isinstance(evidence.get(column), dict):
        return dict(evidence[column])
    normalized = column.strip().casefold()
    for key, value in evidence.items():
        if str(key).strip().casefold() == normalized and isinstance(value, dict):
            return dict(value)
    return {}


def _classify_nonliteral_cell(
    row_idx: int,
    column: str,
    value: Any,
    row: Dict[str, Any],
    description: str,
    unified_space: UnifiedCoordinateSpace,
    source_text: str,
) -> CellGroundingResult:
    """Classify a literal miss without treating absence as proof of hallucination."""
    normalized_column = column.strip().lower()
    has_row_evidence = _has_row_evidence(row)
    description_lower = description.lower()
    direct_candidates = _direct_reported_numeric_candidates(column, source_text)
    if direct_candidates and not _numeric_matches_any(value, direct_candidates):
        return CellGroundingResult(
            row=row_idx,
            column=column,
            value=str(value),
            found_in_pdf=False,
            page=None,
            hallucination_probability=1.0,
            reason=(
                "Extracted value conflicts with explicit source-reported values "
                f"for this field: {', '.join(direct_candidates)}"
            ),
            grounding_status="direct_value_conflict",
            evidence_type="explicit_field_values",
            provenance_complete=False,
            direct_value_candidates=direct_candidates,
        )

    if normalized_column in _REFERENCE_COLUMNS:
        tokens = _meaningful_reference_tokens(value)
        matched = [token for token in tokens if token in source_text]
        if tokens and len(matched) >= max(1, len(tokens) - 1):
            return CellGroundingResult(
                row=row_idx,
                column=column,
                value=str(value),
                found_in_pdf=True,
                page=None,
                hallucination_probability=0.0,
                reason="Bibliographic components found in source metadata",
                grounding_status="metadata_match",
                evidence_type="bibliographic_metadata",
                provenance_complete=True,
                transformation="bibliographic label synthesis",
            )

    scientific_field = any(
        marker in description_lower
        for marker in ("normalized", "coefficient", "scientific", "m^2/s", "m²/s")
    )
    scale_transformation = (
        _scientific_scale_match(value, unified_space) if scientific_field else None
    )
    if scale_transformation and has_row_evidence:
        return CellGroundingResult(
            row=row_idx,
            column=column,
            value=str(value),
            found_in_pdf=True,
            page=None,
            hallucination_probability=0.0,
            reason="Source mantissa found and row has a verified evidence locator",
            grounding_status="authorized_transformation",
            evidence_type="scientific_scale",
            provenance_complete=True,
            transformation=scale_transformation,
        )

    category_transformation = _category_code_match(value, description, source_text)
    if category_transformation and has_row_evidence:
        return CellGroundingResult(
            row=row_idx,
            column=column,
            value=str(value),
            found_in_pdf=True,
            page=None,
            hallucination_probability=0.0,
            reason="Source category label found and schema declares the code mapping",
            grounding_status="authorized_transformation",
            evidence_type="category_code",
            provenance_complete=True,
            transformation=category_transformation,
        )

    declared_ratio = "divided by" in description_lower or "ratio" in description_lower
    if declared_ratio and has_row_evidence:
        operand_evidence = _operand_evidence_for_column(row, column)
        operands_complete = bool(operand_evidence) and all(
            bool(item.get("source_verified"))
            for item in operand_evidence.values()
            if isinstance(item, dict)
        ) and all(isinstance(item, dict) for item in operand_evidence.values())
        return CellGroundingResult(
            row=row_idx,
            column=column,
            value=str(value),
            found_in_pdf=True,
            page=None,
            hallucination_probability=0.1,
            reason=(
                "Schema declares a transformation and every operand has verified provenance"
                if operands_complete
                else "Schema declares a transformation and the row has source evidence, "
                "but operand-level provenance was not recorded"
            ),
            grounding_status=(
                "authorized_transformation" if operands_complete else "declared_transformation"
            ),
            evidence_type=(
                "verified_operands_plus_schema_formula"
                if operands_complete
                else "row_locator_plus_schema_formula"
            ),
            provenance_complete=operands_complete,
            transformation=(
                "schema-declared ratio with verified operands"
                if operands_complete
                else "schema-declared ratio; operands not linked"
            ),
            operand_evidence=operand_evidence,
        )

    if has_row_evidence:
        return CellGroundingResult(
            row=row_idx,
            column=column,
            value=str(value),
            found_in_pdf=True,
            page=None,
            hallucination_probability=0.25,
            reason="Row has verified source evidence; cell-level transformation is not recorded",
            grounding_status="row_evidence_only",
            evidence_type="row_locator",
            provenance_complete=False,
        )

    return CellGroundingResult(
        row=row_idx,
        column=column,
        value=str(value),
        found_in_pdf=False,
        page=None,
        hallucination_probability=0.5,
        reason="No literal match, authorized transformation, or verified row evidence",
        grounding_status="unresolved",
        evidence_type="none",
        provenance_complete=False,
    )


def run_source_grounding(
    extracted_data: List[Dict[str, Any]],
    pdf_paths: List[str],
    field_definitions: Optional[Dict[str, str]] = None,
    verbose: bool = True
) -> SourceGroundingReport:
    """
    Run source grounding validation on extracted data.
    
    For each extracted value, checks if it exists in the source PDFs.
    
    Args:
        extracted_data: List of extracted rows (dictionaries)
        pdf_paths: List of paths to source PDF files
        verbose: Print progress information
        
    Returns:
        SourceGroundingReport with grounding scores and per-cell results
    """
    if verbose:
        print("\n" + "=" * 80)
        print("SOURCE GROUNDING VALIDATION")
        print("=" * 80)
    
    unified_space = UnifiedCoordinateSpace()
    total_words = 0
    
    for pdf_path in pdf_paths:
        if os.path.isfile(pdf_path):
            word_count = unified_space.add_paper(pdf_path)
            total_words += word_count
            if verbose:
                print(f"  → Loaded {word_count:,} words from {os.path.basename(pdf_path)}")
    
    if verbose:
        print(f"  → Total: {total_words:,} words from {len(pdf_paths)} PDFs")
    
    field_definitions = field_definitions or {}
    source_text = _source_text(unified_space)
    per_cell_results: List[CellGroundingResult] = []
    cells_found = 0
    cells_not_found = 0
    literal_cells_found = 0
    
    for row_idx, row in enumerate(extracted_data):
        for column, value in row.items():
            if value is None or value == "" or str(value).strip() == "":
                continue
            
            if column.startswith("_") or column in ["__source", "row_index"]:
                continue
            
            coord = unified_space.find_value_in_pdf(value, fuzzy=True)
            
            if coord is not None:
                cells_found += 1
                literal_cells_found += 1
                per_cell_results.append(CellGroundingResult(
                    row=row_idx,
                    column=column,
                    value=str(value),
                    found_in_pdf=True,
                    page=coord.page,
                    hallucination_probability=0.0,
                    reason="Literal value found in PDF",
                    grounding_status="direct_literal",
                    evidence_type="literal_text",
                    literal_match=True,
                    provenance_complete=True,
                ))
            else:
                result = _classify_nonliteral_cell(
                    row_idx=row_idx,
                    column=column,
                    value=value,
                    row=row,
                    description=field_definitions.get(column, ""),
                    unified_space=unified_space,
                    source_text=source_text,
                )
                per_cell_results.append(result)
                if result.found_in_pdf:
                    cells_found += 1
                else:
                    cells_not_found += 1
    
    cells_checked = cells_found + cells_not_found
    grounding_score = cells_found / cells_checked if cells_checked > 0 else 0.0
    literal_match_score = literal_cells_found / cells_checked if cells_checked > 0 else 0.0
    provenance_complete_count = sum(1 for c in per_cell_results if c.provenance_complete)
    provenance_completeness_score = (
        provenance_complete_count / cells_checked if cells_checked > 0 else 0.0
    )
    status_counts = dict(Counter(c.grounding_status for c in per_cell_results))
    cells_transformed = sum(
        status_counts.get(status, 0)
        for status in ("authorized_transformation", "declared_transformation")
    )
    cells_contextual = status_counts.get("row_evidence_only", 0) + status_counts.get("metadata_match", 0)
    literal_cells_not_found = cells_checked - literal_cells_found
    
    if verbose:
        print(f"\n  Results:")
        print(f"    Cells checked: {cells_checked}")
        print(f"    Evidence-supported: {cells_found} ({grounding_score:.1%})" if cells_checked > 0 else "    Evidence-supported: 0")
        print(f"    Unresolved: {cells_not_found} ({cells_not_found/cells_checked:.1%})" if cells_checked > 0 else "    Unresolved: 0")
        print(f"    Literal match score: {literal_match_score:.1%}")
        print(f"    Provenance completeness: {provenance_completeness_score:.1%}")
        print(f"    Grounding states: {status_counts}")
        print("=" * 80)
    
    return SourceGroundingReport(
        grounding_score=grounding_score,
        cells_checked=cells_checked,
        cells_found=cells_found,
        cells_not_found=cells_not_found,
        per_cell=per_cell_results,
        literal_match_score=literal_match_score,
        provenance_completeness_score=provenance_completeness_score,
        cells_direct=status_counts.get("direct_literal", 0),
        cells_transformed=cells_transformed,
        cells_contextual=cells_contextual,
        cells_unresolved=(
            status_counts.get("unresolved", 0)
            + status_counts.get("direct_value_conflict", 0)
        ),
        literal_cells_not_found=literal_cells_not_found,
        status_counts=status_counts,
    )


def save_source_grounding_report(report: SourceGroundingReport, output_path: str):
    """Save source grounding report to JSON file."""
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(report.to_dict(), f, indent=2, ensure_ascii=False)


def load_source_grounding_report(input_path: str) -> Optional[SourceGroundingReport]:
    """Load source grounding report from JSON file."""
    if not os.path.isfile(input_path):
        return None
    
    with open(input_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    per_cell = [CellGroundingResult(**cell) for cell in data.get("per_cell", [])]
    
    return SourceGroundingReport(
        grounding_score=data.get("grounding_score", 0.0),
        cells_checked=data.get("cells_checked", 0),
        cells_found=data.get("cells_found", 0),
        cells_not_found=data.get("cells_not_found", 0),
        per_cell=per_cell,
        literal_match_score=data.get("literal_match_score", data.get("grounding_score", 0.0)),
        provenance_completeness_score=data.get(
            "provenance_completeness_score", data.get("grounding_score", 0.0)
        ),
        cells_direct=data.get("cells_direct", data.get("cells_found", 0)),
        cells_transformed=data.get("cells_transformed", 0),
        cells_contextual=data.get("cells_contextual", 0),
        cells_unresolved=data.get("cells_unresolved", data.get("cells_not_found", 0)),
        literal_cells_not_found=data.get("literal_cells_not_found", data.get("cells_not_found", 0)),
        status_counts=data.get("status_counts", {}),
    )
