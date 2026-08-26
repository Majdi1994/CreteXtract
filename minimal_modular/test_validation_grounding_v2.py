import os
import sys
import types
import unittest
from dataclasses import dataclass
from unittest.mock import patch


# The production environment installs requests. Keep these deterministic unit
# tests importable in minimal developer environments that only exercise the
# validation modules and never make HTTP calls.
try:
    import requests  # noqa: F401
except ImportError:
    sys.modules["requests"] = types.ModuleType("requests")

from validation.ai_report_generator import build_ai_report_prompt, generate_ai_report
from validation.cell_scoring import compute_cell_scores
from validation.error_classifier import classify_errors
from validation.row_count_validator import RowCountValidationReport
from validation.source_grounding import (
    CellGroundingResult,
    SourceGroundingReport,
    run_source_grounding,
)


@dataclass
class _Word:
    text: str
    page: int = 0


class _FakeSpace:
    def __init__(self):
        self.all_words = [
            _Word("splash"),
            _Word("10.0"),
            _Word("Thomas"),
            _Word("Bamforth"),
            _Word("1999"),
        ]

    def add_paper(self, _path):
        return len(self.all_words)

    def find_value_in_pdf(self, value, fuzzy=True):
        del fuzzy
        normalized = str(value).replace(",", ".")
        for word in self.all_words:
            if word.text.replace(",", ".") == normalized:
                return word
        return None


class GroundingV2Tests(unittest.TestCase):
    @patch("validation.source_grounding.os.path.isfile", return_value=True)
    @patch("validation.source_grounding.UnifiedCoordinateSpace", _FakeSpace)
    def test_authorized_transformations_are_not_hallucinations(self, _isfile):
        rows = [{
            "Zone": "0",
            "Rf": "0.3015",
            "D": "1.0E-11",
            "Ref": "Thomas and Bamforth 1999",
            "__source": "11.pdf",
            "__evidence_ids": ["Table 4"],
            "__provenance_class": "direct_table",
        }]
        definitions = {
            "Zone": "Exposure zone coded as an integer (0 for splash, 1 for tidal).",
            "Rf": "Fly-ash mass divided by total binder mass.",
            "D": "Diffusion coefficient normalized to m^2/s.",
        }

        report = run_source_grounding(
            rows,
            ["11.pdf"],
            field_definitions=definitions,
            verbose=False,
        )

        self.assertEqual(report.cells_not_found, 0)
        self.assertEqual(report.grounding_score, 1.0)
        statuses = {cell.column: cell.grounding_status for cell in report.per_cell}
        self.assertEqual(statuses["Zone"], "authorized_transformation")
        self.assertEqual(statuses["Rf"], "declared_transformation")
        self.assertEqual(statuses["D"], "authorized_transformation")
        self.assertEqual(statuses["Ref"], "metadata_match")

        errors = classify_errors(None, report, None, verbose=False)
        self.assertEqual(errors.error_counts["NOT_FOUND_IN_SOURCE"], 0)

    @patch("validation.source_grounding.os.path.isfile", return_value=True)
    @patch("validation.source_grounding.UnifiedCoordinateSpace", _FakeSpace)
    def test_unresolved_cell_requires_absence_of_literal_transform_and_locator(self, _isfile):
        report = run_source_grounding(
            [{"Value": "not-in-source"}],
            ["source.pdf"],
            verbose=False,
        )
        self.assertEqual(report.cells_not_found, 1)
        self.assertEqual(report.per_cell[0].grounding_status, "unresolved")
        self.assertLess(report.per_cell[0].hallucination_probability, 1.0)

    def test_accuracy_excludes_optional_and_block_metadata_blanks(self):
        rows = [
            {"Cs": "0.35", "D": "9.5E-12", "Ref": "Study 11", "T": None, "__source": "11.pdf"},
            {"Cs": "0.69", "D": "3.0E-12", "Ref": None, "T": None, "__source": "11.pdf"},
        ]
        per_cell = []
        for row_idx, row in enumerate(rows):
            for column in ("Cs", "D", "Ref"):
                if row[column] is not None:
                    per_cell.append(CellGroundingResult(
                        row=row_idx,
                        column=column,
                        value=row[column],
                        found_in_pdf=True,
                        page=0,
                        hallucination_probability=0.0,
                        reason="test",
                        grounding_status="direct_literal",
                        literal_match=True,
                        provenance_complete=True,
                    ))
        grounding = SourceGroundingReport(
            grounding_score=1.0,
            cells_checked=5,
            cells_found=5,
            cells_not_found=0,
            per_cell=per_cell,
        )

        report = compute_cell_scores(
            rows,
            grounding_report=grounding,
            schema_fields=["Cs", "D", "Ref", "T"],
            verbose=False,
        )

        self.assertEqual(report.table_score, 100.0)
        self.assertEqual(report.scored_cells, 5)
        self.assertEqual(report.intentional_blank_cells, 1)
        self.assertEqual(report.missing_cells, 2)
        self.assertEqual(report.coverage_score, 0.75)
        ref_blank = next(c for c in report.cell_scores if c.row == 1 and c.column == "Ref")
        self.assertTrue(ref_blank.excluded_from_accuracy)
        self.assertEqual(ref_blank.blank_reason, "intentional_block_metadata_continuation")
        self.assertEqual(ref_blank.penalties, [])

    def test_ai_prompt_prohibits_false_grounding_and_trend_inferences(self):
        prompt = build_ai_report_prompt(
            total_rows=18,
            total_columns=12,
            accepted_rows=18,
            rejected_rows=0,
            grounding_score=1.0,
            row_count_accuracy=1.0,
            avg_coverage=0.833,
            avg_outlier_rate=0.0,
            error_counts={},
            validation_pass_rate=1.0,
            low_coverage_columns=["T", "Csw"],
            high_outlier_columns=[],
            sources_with_mismatch=[],
            literal_match_score=0.331,
            provenance_completeness_score=0.54,
            grounding_status_counts={"declared_transformation": 72},
            intentional_block_metadata_columns=["Ref"],
        )
        self.assertIn("literal text miss is not proof of hallucination", prompt)
        self.assertIn("Do not claim monotonic", prompt)
        self.assertIn("first row of each source block", prompt)
        self.assertIn("Cell-level provenance completeness: 54.0%", prompt)

    @patch("validation.ai_report_generator.call_openai")
    def test_llm_narrative_cannot_override_deterministic_quality_score(self, call_openai):
        call_openai.return_value = {"choices": [{"message": {"content": """
        {
          "overall_quality_score": 12,
          "data_completeness": "1%",
          "grounding_confidence": "2%",
          "row_count_accuracy": "3%",
          "issues": [],
          "recommendations": [],
          "summary": "Advisory narrative."
        }
        """}}]}
        report = generate_ai_report(
            total_rows=18,
            total_columns=12,
            accepted_rows=18,
            rejected_rows=0,
            grounding_score=1.0,
            row_count_accuracy=1.0,
            avg_coverage=0.8333,
            avg_outlier_rate=0.0,
            error_counts={},
            validation_pass_rate=1.0,
            provenance_completeness_score=0.56,
            verbose=False,
        )
        self.assertEqual(report.overall_quality_score, 89)
        self.assertEqual(report.narrative_model_score, 12)
        self.assertEqual(report.data_completeness, "83% effective coverage")
        self.assertIn("not benchmarked", report.row_count_accuracy)


if __name__ == "__main__":
    unittest.main()
