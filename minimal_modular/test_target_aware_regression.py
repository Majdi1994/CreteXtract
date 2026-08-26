"""Regression tests for target-aware cardinality and validation semantics."""

import pathlib
import sys
import types
import unittest

import pandas as pd

from observation_manifest import (
    build_observation_manifest_prompt,
    parse_observation_manifest,
    resolve_extraction_mode,
)
from row_counter import build_row_counting_prompt, extract_counting_rules
from row_integrity import parse_schema_role_directives, scan_rows
# Load the validation modules without executing validation/__init__.py, whose
# optional reporting imports require provider dependencies irrelevant to these
# deterministic rule-engine tests.
validation_package = types.ModuleType("validation")
validation_package.__path__ = [str(pathlib.Path(__file__).with_name("validation"))]
sys.modules.setdefault("validation", validation_package)

from validation.rule_engine import RuleEngine
from validation.rule_types import (
    RuleDefinition,
    RuleScope,
    RuleSeverity,
    ValidationConfig,
)


SCHEMA_FIELDS = [
    "zone",
    "rf",
    "rb",
    "w_b",
    "rfa",
    "rca",
    "t_temp",
    "csw",
    "t_duration",
    "cs",
    "d",
    "ref",
]


class TargetAwareRegressionTests(unittest.TestCase):
    def test_explicit_target_directive_resolves_canonical_fields(self):
        roles = parse_schema_role_directives(
            "TARGET_FIELDS: cs, d\nINPUT_FIELDS: zone, rf, rb, w_b, rfa, rca, t_temp, csw, t_duration",
            SCHEMA_FIELDS,
        )
        self.assertEqual(roles["target_fields"], ["cs", "d"])
        self.assertNotIn("cs", roles["input_fields"])

    def test_explicit_target_pair_prose_resolves_existing_fields(self):
        roles = parse_schema_role_directives(
            "Every final row must contain a numeric target pair:\n\n"
            "• cs: surface concentration; and\n"
            "• d: apparent diffusion coefficient.\n\n"
            "The pair must share one observation identity.",
            SCHEMA_FIELDS,
        )
        self.assertEqual(roles["target_fields"], ["cs", "d"])

    def test_target_pair_resolves_through_canonical_schema_mapping(self):
        canonical_fields = ["surface_chloride_wt_pct", "diffusion_coefficient_m2s"]
        roles = parse_schema_role_directives(
            "Every final row must contain a numeric target pair:\n"
            "• Cs: surface chloride concentration; and\n"
            "• D: apparent diffusion coefficient.\n",
            canonical_fields,
            field_aliases={
                "surface_chloride_wt_pct": "Cs",
                "diffusion_coefficient_m2s": "D",
            },
        )
        self.assertEqual(roles["target_fields"], canonical_fields)

    def test_case_sensitive_temperature_and_duration_aliases_remain_distinct(self):
        canonical_fields = ["zone", "t_temp", "t_time", "cs", "d"]
        roles = parse_schema_role_directives(
            "CANONICAL_INPUT_FIELDS=Zone,T,t\nCANONICAL_TARGET_FIELDS=Cs,D",
            canonical_fields,
            field_aliases={
                "zone": "Zone",
                "t_temp": "T",
                "t_time": "t",
                "cs": "Cs",
                "d": "D",
            },
        )
        self.assertEqual(roles["input_fields"], ["zone", "t_temp", "t_time"])
        self.assertEqual(roles["target_fields"], ["cs", "d"])

    def test_counter_receives_complete_bounded_instruction_set(self):
        instructions = (
            "ROW COUNT RULES\nOne row per condition.\n\n"
            "TARGET COMPLETENESS\nEvery final row must contain both cs and d.\n"
        )
        self.assertIn("Every final row", extract_counting_rules(instructions))
        prompt = build_row_counting_prompt(
            instructions,
            "paper text",
            target_fields=["cs", "d"],
        )
        self.assertIn('["cs", "d"]', prompt)
        self.assertIn("every declared target", prompt)

    def test_manifest_excludes_incomplete_target_conditions(self):
        prompt = build_observation_manifest_prompt(
            instructions="TARGET_FIELDS: cs, d",
            pdf_text="paper text",
            expected_count=30,
            row_definition="one chloride profile with a complete target pair",
            schema_fields=SCHEMA_FIELDS,
            target_fields=["cs", "d"],
            enforce_expected_count=False,
        )
        self.assertIn("include an observation only when every declared target", prompt)
        self.assertIn("must not enter the extraction manifest", prompt)

    def test_reconstruction_counter_preserves_full_profile_universe(self):
        instructions = (
            "EXTRACTION_MODE: profile_reconstruction\n"
            "RECONSTRUCTION_METHOD: fick_1d_erfc\n"
        )
        counter_prompt = build_row_counting_prompt(
            instructions,
            "Three mixes, two surfaces, profiles at five ages.",
            target_fields=["cs", "d"],
        )
        self.assertIn("count every distinct source-reported experimental profile", counter_prompt)
        self.assertIn("do not remove the profile from the count", counter_prompt)
        self.assertIn("Do not prefer a smaller candidate", counter_prompt)

        manifest_prompt = build_observation_manifest_prompt(
            instructions=instructions,
            pdf_text="Figure 1 contains the chloride profiles.",
            expected_count=6,
            row_definition="one mixture x surface x age profile",
            target_fields=["cs", "d"],
            enforce_expected_count=False,
        )
        self.assertIn("every distinct source-reported experimental profile", manifest_prompt)
        self.assertIn("Mark reconstructable targets as derived", manifest_prompt)
        self.assertIn("Do not shrink the experimental profile universe", manifest_prompt)
        self.assertNotIn("must not enter the extraction manifest", manifest_prompt)

    def test_source_reported_mode_is_default_and_reconstruction_is_explicit(self):
        self.assertEqual(resolve_extraction_mode("Extract rows.")["mode"], "source_reported")
        resolved = resolve_extraction_mode(
            "EXTRACTION_MODE: profile_reconstruction\n"
            "RECONSTRUCTION_METHOD: bounded least-squares Fick fit"
        )
        self.assertEqual(resolved["mode"], "profile_reconstruction")
        self.assertIn("least-squares", resolved["reconstruction_method"])

    def test_figure_only_targets_require_a_separate_recovery_stage(self):
        response = '{"status":"accepted","row_definition":"one profile","observations":[' \
            '{"descriptor":"M1","evidence":{"kind":"figure","locator":"Figure 3"},' \
            '"target_availability":{"cs":"figure_only","d":"figure_only"}}]}'
        manifest = parse_observation_manifest(
            response,
            expected_count=1,
            target_fields=["cs", "d"],
        )
        self.assertEqual(manifest.status, "partial")
        self.assertEqual(
            sum(issue.startswith("FIGURE_VALUE_RECOVERY_REQUIRED:") for issue in manifest.issues),
            2,
        )

    def test_complete_target_gate_quarantines_missing_pairs(self):
        rows = [
            {"zone": 1, "cs": 0.5, "d": 3.3e-12, "__source": "15.pdf"},
            {"zone": 1, "cs": None, "d": None, "__source": "15.pdf"},
        ]
        result = scan_rows(
            rows,
            ["zone", "cs", "d"],
            target_fields=["cs", "d"],
            require_complete_targets=True,
        )
        self.assertEqual(len(result.rows), 1)
        self.assertEqual(result.summary["incomplete_target_rows_quarantined"], 1)
        self.assertEqual(result.summary["canonical_target_fields"], ["cs", "d"])
        self.assertEqual(result.summary["target_completeness_pct"], 50.0)

    def test_python_expressions_are_acceptance_conditions(self):
        config = ValidationConfig(
            name="range test",
            description="",
            rules=[
                RuleDefinition(
                    rule_id="WB_RANGE",
                    name="w/b range",
                    description="",
                    scope=RuleScope.ROW,
                    severity=RuleSeverity.ERROR,
                    columns=["w_b"],
                    python_expression="pd.to_numeric(df['w_b'], errors='coerce').between(0.30, 0.75)",
                )
            ],
        )
        report = RuleEngine(config).validate(pd.DataFrame({"w_b": [0.45, 1.10]}))
        self.assertTrue(report.row_results[0]["WB_RANGE"])
        self.assertTrue(report.row_results[0]["row_accept_candidate"])
        self.assertFalse(report.row_results[1]["WB_RANGE"])
        self.assertFalse(report.row_results[1]["row_accept_candidate"])


if __name__ == "__main__":
    unittest.main()
