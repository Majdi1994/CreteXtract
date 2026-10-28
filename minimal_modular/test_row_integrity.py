import os
import tempfile
import unittest

from row_integrity import (
    canonicalize_value,
    parse_schema_role_directives,
    scan_rows,
    write_integrity_artifacts,
)


SCHEMA = ["Zone", "Rf", "Rb", "w/b", "Rfa", "Rca", "T", "Csw", "t", "Cs", "D", "Ref."]
VERBOSE_SCHEMA = [
    "exposure_zone",
    "fly_ash_fraction",
    "slag_fraction",
    "water_binder_ratio",
    "fine_aggregate_ratio",
    "coarse_aggregate_ratio",
    "temperature",
    "seawater_chloride_concentration",
    "exposure_duration",
    "surface_chloride",
    "diffusion_coefficient",
    "reference",
]
INPUT_FIELDS = ["Zone", "Rf", "Rb", "w/b", "Rfa", "Rca", "T", "Csw", "t"]
TARGET_FIELDS = ["Cs", "D"]
VERBOSE_INPUT_FIELDS = VERBOSE_SCHEMA[:9]
VERBOSE_TARGET_FIELDS = VERBOSE_SCHEMA[9:11]


def make_row(**overrides):
    row = {
        "Zone": 1,
        "Rf": 0,
        "Rb": 0,
        "w/b": 0.4,
        "Rfa": 1.5,
        "Rca": 2.3,
        "T": 10,
        "Csw": 19.8,
        "t": 1.0,
        "Cs": 0.35,
        "D": 9.5e-12,
        "Ref.": "Example paper",
        "__source": "study_11.pdf",
    }
    row.update(overrides)
    return row


class RowIntegrityTests(unittest.TestCase):
    def test_prompt_role_directives_are_explicit_and_schema_locked(self):
        roles = parse_schema_role_directives(
            'CANONICAL_INPUT_FIELDS=["Zone", "t"]\nTARGET_FIELDS: Cs, D, invented',
            SCHEMA,
        )
        self.assertEqual(roles["input_fields"], ["Zone", "t"])
        self.assertEqual(roles["target_fields"], ["Cs", "D"])

    def test_free_form_prose_does_not_guess_schema_roles(self):
        roles = parse_schema_role_directives(
            "The outputs are surface chloride Cs and diffusion coefficient D.",
            SCHEMA,
        )
        self.assertEqual(roles, {"input_fields": [], "target_fields": []})

    def test_numeric_formatting_is_canonical(self):
        self.assertEqual(canonicalize_value("0.4000"), canonicalize_value(0.4))
        self.assertEqual(canonicalize_value("9.5E-12"), canonicalize_value(9.5e-12))

    def test_exact_duplicate_is_preserved_by_default_even_if_reference_cell_differs(self):
        first = make_row()
        duplicate = make_row(**{"w/b": "0.4000", "Ref.": ""})
        result = scan_rows([first, duplicate], SCHEMA)
        self.assertEqual(len(result.rows), 2)
        self.assertEqual(result.summary["exact_duplicates_detected"], 1)
        self.assertEqual(result.summary["exact_duplicates_removed"], 0)
        self.assertEqual(result.summary["exact_duplicates_preserved_for_review"], 1)

    def test_exact_duplicate_removal_requires_explicit_opt_in(self):
        first = make_row()
        duplicate = make_row(**{"w/b": "0.4000", "Ref.": ""})
        result = scan_rows(
            [first, duplicate],
            SCHEMA,
            remove_exact_duplicates=True,
        )
        self.assertEqual(len(result.rows), 1)
        self.assertEqual(result.summary["exact_duplicates_removed"], 1)

    def test_same_inputs_with_different_targets_are_preserved_for_review(self):
        first = make_row(Cs=0.35, D=9.5e-12)
        second = make_row(Cs=0.42, D=8.1e-12)
        result = scan_rows(
            [first, second],
            SCHEMA,
            input_fields=INPUT_FIELDS,
            target_fields=TARGET_FIELDS,
        )
        self.assertEqual(len(result.rows), 2)
        self.assertEqual(result.summary["exact_duplicates_removed"], 0)
        self.assertEqual(result.summary["repeated_input_groups_for_review"], 1)

    def test_same_row_from_different_sources_is_preserved(self):
        first = make_row(__source="study_a.pdf")
        second = make_row(__source="study_b.pdf")
        result = scan_rows([first, second], SCHEMA)
        self.assertEqual(len(result.rows), 2)

    def test_identical_visible_rows_with_distinct_observation_ids_are_preserved(self):
        first = make_row(__observation_id="obs_000001")
        second = make_row(__observation_id="obs_000002")
        result = scan_rows([first, second], SCHEMA)
        self.assertEqual(len(result.rows), 2)
        self.assertEqual(result.summary["exact_duplicates_removed"], 0)

    def test_identical_rows_with_same_observation_id_are_audited_as_duplicates(self):
        first = make_row(__observation_id="obs_000001")
        duplicate = make_row(__observation_id="obs_000001")
        result = scan_rows([first, duplicate], SCHEMA)
        self.assertEqual(len(result.rows), 2)
        self.assertEqual(result.summary["exact_duplicates_preserved_for_review"], 1)
        self.assertEqual(result.duplicate_rows, [duplicate])

        with tempfile.TemporaryDirectory() as directory:
            write_integrity_artifacts(result, directory)
            self.assertTrue(
                os.path.isfile(os.path.join(directory, "row_integrity_duplicate_rows.json"))
            )

    def test_verbose_chloride_schema_detects_same_input_conflicts(self):
        base = {
            "exposure_zone": 1,
            "fly_ash_fraction": 0,
            "slag_fraction": 0,
            "water_binder_ratio": 0.4,
            "fine_aggregate_ratio": 1.5,
            "coarse_aggregate_ratio": 2.3,
            "temperature": 10,
            "seawater_chloride_concentration": 19.8,
            "exposure_duration": 1,
            "surface_chloride": 0.35,
            "diffusion_coefficient": 9.5e-12,
            "reference": "Example",
            "__source": "study.pdf",
        }
        changed = dict(base, surface_chloride=0.42)
        result = scan_rows(
            [base, changed],
            VERBOSE_SCHEMA,
            input_fields=VERBOSE_INPUT_FIELDS,
            target_fields=VERBOSE_TARGET_FIELDS,
        )
        self.assertEqual(result.summary["repeated_input_groups_for_review"], 1)

    def test_generic_schema_uses_declared_roles_without_domain_assumptions(self):
        schema = ["material", "age", "response_a", "response_b", "reference"]
        first = {
            "material": "M1",
            "age": 28,
            "response_a": 10,
            "response_b": 20,
            "reference": "Source",
            "__source": "study.pdf",
        }
        second = dict(first, response_a=11)
        result = scan_rows(
            [first, second],
            schema,
            input_fields=["material", "age"],
            target_fields=["response_a", "response_b"],
        )
        self.assertEqual(len(result.rows), 2)
        self.assertEqual(result.summary["repeated_input_groups_for_review"], 1)

    def test_artifacts_do_not_modify_user_rows(self):
        result = scan_rows([make_row(), make_row()], SCHEMA)
        with tempfile.TemporaryDirectory() as directory:
            write_integrity_artifacts(result, directory)
            self.assertTrue(os.path.isfile(os.path.join(directory, "row_integrity_report.json")))
            self.assertTrue(os.path.isfile(os.path.join(directory, "row_integrity_ledger.csv")))
        self.assertNotIn("canonical_row_id", result.rows[0])

    def test_raw_scan_reports_but_preserves_incomplete_targets(self):
        result = scan_rows(
            [make_row(D="")],
            SCHEMA,
            input_fields=INPUT_FIELDS,
            target_fields=TARGET_FIELDS,
        )
        self.assertEqual(len(result.rows), 1)
        self.assertEqual(result.summary["rows_missing_required_targets"], 1)
        self.assertEqual(result.summary["target_completeness_pct"], 0.0)

    def test_validated_scan_quarantines_incomplete_targets(self):
        result = scan_rows(
            [make_row(), make_row(D="")],
            SCHEMA,
            input_fields=INPUT_FIELDS,
            target_fields=TARGET_FIELDS,
            require_complete_targets=True,
        )
        self.assertEqual(len(result.rows), 1)
        self.assertEqual(result.summary["incomplete_target_rows_quarantined"], 1)
        self.assertEqual(result.summary["target_completeness_pct"], 50.0)
        self.assertEqual(result.summary["retained_target_completeness_pct"], 100.0)

    def test_validated_scan_quarantines_lost_diffusion_exponent(self):
        valid = make_row(D=3.4e-12)
        invalid = make_row(D=3.4)
        invalid["__observation_id"] = "invalid_units"
        result = scan_rows(
            [valid, invalid],
            SCHEMA,
            input_fields=INPUT_FIELDS,
            target_fields=TARGET_FIELDS,
            require_complete_targets=True,
        )
        self.assertEqual(len(result.rows), 1)
        self.assertEqual(result.summary["invalid_target_unit_rows_quarantined"], 1)
        self.assertEqual(result.ledger[-1]["action"], "quarantined_invalid_target_units")


if __name__ == "__main__":
    unittest.main()
