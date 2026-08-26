import os
import json
import sys
import tempfile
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

import llm_client
from validation.ai_report_generator import build_ai_report_prompt, generate_ai_report
from validation.cell_scoring import compute_cell_scores
from validation.error_classifier import classify_errors
from validation.enhanced_validation import _load_schema_context
from validation.objective_assessment import generate_objective_assessment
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


class _DirectRatioSpace(_FakeSpace):
    def __init__(self):
        self.all_words = [
            _Word("Table"),
            _Word("1"),
            _Word("water-to-binder"),
            _Word("ratio"),
            _Word("0.66"),
            _Word("0.54"),
            _Word("0.48"),
        ]


class GroundingV2Tests(unittest.TestCase):
    @patch("llm_client.call_gemini_api")
    def test_per_call_timeout_overrides_extraction_scale_timeout(self, gemini_call):
        gemini_call.return_value = {"choices": [{"message": {"content": "{}"}}]}
        llm_client.call_openai(
            system_prompt="system",
            user_prompt="user",
            use_cache=False,
            provider="gemini",
            timeout_seconds=60,
        )
        self.assertEqual(gemini_call.call_args.args[3], 60)

    def test_schema_context_loader_returns_field_roles(self):
        with tempfile.TemporaryDirectory() as directory:
            with open(
                os.path.join(directory, "schema_mapping.json"),
                "w",
                encoding="utf-8",
            ) as handle:
                json.dump({
                    "fieldDefs": [{"name": "w_b", "description": "Water/binder ratio"}],
                    "inputFields": ["w_b"],
                    "targetFields": ["Cs", "D"],
                }, handle)
            context = _load_schema_context(directory)
        self.assertEqual(context["field_definitions"]["w_b"], "Water/binder ratio")
        self.assertEqual(context["input_fields"], ["w_b"])
        self.assertEqual(context["target_fields"], ["Cs", "D"])

    @patch("validation.source_grounding.os.path.isfile", return_value=True)
    @patch("validation.source_grounding.UnifiedCoordinateSpace", _DirectRatioSpace)
    def test_recalculated_ratio_conflicting_with_direct_source_value_is_hard_error(
        self, _isfile
    ):
        rows = [{
            "w_b": "0.6597",
            "__source": "11.pdf",
            "__evidence_ids": ["Table 1"],
            "__provenance_class": "direct_table",
        }]
        grounding = run_source_grounding(
            rows,
            ["11.pdf"],
            field_definitions={"w_b": "Water-to-binder ratio."},
            verbose=False,
        )
        cell = grounding.per_cell[0]
        self.assertEqual(cell.grounding_status, "direct_value_conflict")
        self.assertEqual(cell.direct_value_candidates, ["0.66", "0.54", "0.48"])
        self.assertFalse(cell.found_in_pdf)

        errors = classify_errors(None, grounding, None, verbose=False)
        self.assertEqual(errors.error_counts["DIRECT_VALUE_CONFLICT"], 1)
        self.assertEqual(errors.error_counts["NOT_FOUND_IN_SOURCE"], 0)

        scoring = compute_cell_scores(
            rows,
            grounding_report=grounding,
            error_report=errors,
            schema_fields=["w_b"],
            verbose=False,
        )
        self.assertEqual(scoring.table_score, 0.0)
        self.assertIn("DIRECT_VALUE_CONFLICT", scoring.cell_scores[0].penalties[0])

    @patch("validation.source_grounding.os.path.isfile", return_value=True)
    @patch("validation.source_grounding.UnifiedCoordinateSpace", _FakeSpace)
    def test_declared_ratio_is_complete_only_with_verified_operand_provenance(
        self, _isfile
    ):
        report = run_source_grounding(
            [{
                "Rf": "0.3015",
                "__source": "11.pdf",
                "__evidence_ids": ["Table 1"],
                "__provenance_class": "direct_table",
                "__operand_evidence": {
                    "Rf": {
                        "fly_ash_mass": {"value": 120, "source_verified": True},
                        "binder_mass": {"value": 398, "source_verified": True},
                    }
                },
            }],
            ["11.pdf"],
            field_definitions={"Rf": "Fly-ash mass divided by binder mass."},
            verbose=False,
        )
        cell = report.per_cell[0]
        self.assertEqual(cell.grounding_status, "authorized_transformation")
        self.assertTrue(cell.provenance_complete)
        self.assertEqual(cell.evidence_type, "verified_operands_plus_schema_formula")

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

    @patch("validation.ai_report_generator.call_openai")
    def test_disabled_ai_narrative_makes_no_network_call(self, call_openai):
        report = generate_ai_report(
            total_rows=18,
            total_columns=12,
            accepted_rows=18,
            rejected_rows=0,
            grounding_score=0.98,
            row_count_accuracy=1.0,
            avg_coverage=0.83,
            avg_outlier_rate=0.0,
            error_counts={"DIRECT_VALUE_CONFLICT": 3},
            validation_pass_rate=1.0,
            enable_llm=False,
            verbose=False,
        )
        call_openai.assert_not_called()
        self.assertFalse(report.narrative_enabled)
        self.assertIn("disabled", report.summary)

    @patch("validation.objective_assessment.call_openai")
    def test_disabled_objective_assessment_makes_no_network_call(self, call_openai):
        report = generate_objective_assessment(
            extracted_data=[{"Cs": 0.35, "D": 9.5e-12}],
            output_dir="/unused/exports/run-id",
            run_id="run-id",
            schema_columns=["Cs", "D"],
            enable_llm=False,
            verbose=False,
        )
        call_openai.assert_not_called()
        self.assertFalse(report.llm_enabled)
        self.assertEqual(report.assessment_method, "disabled_optional_advisory")


if __name__ == "__main__":
    unittest.main()
