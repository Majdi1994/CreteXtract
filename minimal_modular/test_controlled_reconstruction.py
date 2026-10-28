import json
import os
import tempfile
import unittest
from types import SimpleNamespace

from cardinality_recovery import reconcile_manifest_rows, write_cardinality_artifacts
from durability_expert import DurabilityExpert
from evidence_graph import build_evidence_graph
from observation_manifest import (
    build_observation_manifest_prompt,
    parse_observation_manifest,
    run_observation_manifest_phase,
    resolve_observation_plan,
    segment_source_content,
)
from prompt_builder import (
    _evidence_focused_content,
    record_evidence_windowing_audit,
    synthesize_constrained_extraction_prompt,
)
from row_integrity import scan_rows


def observation(observation_id, descriptor="M1 at one year"):
    return {
        "id": observation_id,
        "desc": descriptor,
        "dimensions": {"mixture": "M1", "duration": "1 year"},
        "evidence": [{"kind": "table", "label": "Table 2", "locator": "row M1"}],
        "target_availability": {"Cs": "reported", "D": "reported"},
    }


class ObservationManifestTests(unittest.TestCase):
    def test_figure_label_grounds_visual_series_for_later_verification(self):
        response = json.dumps({
            "status": "accepted",
            "row_definition": "one mixture x surface x age profile",
            "observations": [{
                "descriptor": "C-PC cut surface at 35 days",
                "dimensions": {"mixture": "C-PC", "surface": "cut", "age": "35 days"},
                "evidence": [{
                    "kind": "figure",
                    "label": "Figure 1",
                    "locator": "C-PC graph, 35d dotted line",
                }],
                "target_availability": {"cs": "derived", "d": "derived"},
            }],
        })
        manifest = parse_observation_manifest(
            response,
            expected_count=1,
            source_text="Figure 1 presents chloride profiles for all mixtures and ages.",
            target_fields=["cs", "d"],
            extraction_mode="profile_reconstruction",
            reconstruction_method="fick_1d_erfc",
        )
        self.assertEqual(manifest.status, "accepted")
        evidence = manifest.observations[0].evidence[0]
        self.assertTrue(evidence["source_verified"])
        self.assertEqual(
            evidence["verification_method"],
            "figure_label_exact_visual_verification_required",
        )

    def test_blind_manifest_treats_counter_count_as_unverified(self):
        prompt = build_observation_manifest_prompt(
            instructions="Extract eligible observations.",
            pdf_text="Paper text",
            expected_count=30,
            row_definition="one mix x duration",
            enforce_expected_count=False,
        )
        self.assertIn("unverified hypothesis", prompt)
        self.assertIn("Do not pad, truncate, merge, or repeat", prompt)
        self.assertNotIn("Return exactly 30 observation objects", prompt)

    def test_manifest_assigns_stable_internal_ids(self):
        response = json.dumps(
            {
                "status": "accepted",
                "row_definition": "one mixture x duration",
                "observations": [
                    {
                        "id": "paper-M1",
                        "descriptor": "M1 at one year",
                        "dimensions": {"mixture": "M1", "duration": "1 year"},
                        "evidence": {"kind": "table", "locator": "Table 2 row M1"},
                    },
                    {
                        "id": "paper-M2",
                        "descriptor": "M1 at five years",
                        "dimensions": {"mixture": "M1", "duration": "5 years"},
                        "evidence": {"kind": "table", "locator": "Table 2 row M2"},
                    },
                ],
            }
        )
        manifest = parse_observation_manifest(response, expected_count=2)
        self.assertTrue(manifest.complete)
        ids = [item.observation_id for item in manifest.observations]
        self.assertTrue(all(item.startswith("obs_") for item in ids))
        reordered = json.loads(response)
        reordered["observations"].reverse()
        reordered_manifest = parse_observation_manifest(json.dumps(reordered), expected_count=2)
        self.assertEqual(set(ids), {item.observation_id for item in reordered_manifest.observations})
        self.assertEqual(manifest.observations[0].declared_id, "paper-M1")

    def test_declared_alias_does_not_change_semantic_observation_id(self):
        base = {
            "descriptor": "M1 at one year",
            "dimensions": {"mixture": "M1", "duration": "1 year"},
            "evidence": {"kind": "table", "locator": "Table 2 row M1"},
        }
        first = parse_observation_manifest(
            json.dumps({
                "status": "accepted",
                "row_definition": "one mixture x duration",
                "observations": [{"id": "M1-1y", **base}],
            }),
            expected_count=1,
        )
        second = parse_observation_manifest(
            json.dumps({
                "status": "accepted",
                "row_definition": "one mixture x duration",
                "observations": [{"id": "row-1", **base}],
            }),
            expected_count=1,
        )
        self.assertEqual(
            first.observations[0].observation_id,
            second.observations[0].observation_id,
        )

    def test_count_match_with_missing_evidence_is_not_accepted(self):
        manifest = parse_observation_manifest(
            json.dumps({
                "status": "accepted",
                "observations": [{"descriptor": "M1 at one year"}],
            }),
            expected_count=1,
        )
        self.assertEqual(manifest.status, "partial")
        self.assertFalse(manifest.complete)
        self.assertTrue(any(issue.startswith("MISSING_EVIDENCE:") for issue in manifest.issues))

    def test_unverifiable_locator_blocks_controlled_manifest(self):
        manifest = parse_observation_manifest(
            json.dumps({
                "status": "accepted",
                "observations": [{
                    "descriptor": "M1 at one year",
                    "evidence": {"kind": "table", "locator": "Table 999 row never"},
                }],
            }),
            expected_count=1,
            source_text="Table 2 contains M1 at one year.",
            require_verified_evidence=True,
        )
        self.assertEqual(manifest.status, "partial")
        self.assertTrue(any(issue.startswith("UNVERIFIED_EVIDENCE:") for issue in manifest.issues))

    def test_paper_wide_terms_without_local_cooccurrence_do_not_ground_evidence(self):
        source = "Table 2 contains the mixtures. " + ("unrelated text " * 100) + "M1 appears elsewhere."
        manifest = parse_observation_manifest(
            json.dumps({
                "status": "accepted",
                "row_definition": "one mixture x duration",
                "observations": [{
                    "descriptor": "M1 at one year",
                    "evidence": {"kind": "table", "label": "Table 2", "locator": "row M1"},
                }],
            }),
            expected_count=1,
            source_text=source,
            require_verified_evidence=True,
        )
        self.assertEqual(manifest.status, "partial")
        self.assertTrue(any(issue.startswith("UNVERIFIED_EVIDENCE:") for issue in manifest.issues))

    def test_source_segmentation_covers_all_characters(self):
        source = ("section\n" * 20_000) + "END"
        windows = segment_source_content(source, window_chars=20_000, overlap_chars=1_000)
        self.assertGreater(len(windows), 1)
        self.assertEqual(windows[0]["start"], 0)
        self.assertEqual(windows[-1]["end"], len(source))
        self.assertTrue(all(left["end"] >= right["start"] for left, right in zip(windows, windows[1:])))

    def test_truncated_manifest_response_is_retried_without_cache_read(self):
        calls = []

        def fake_llm(**kwargs):
            calls.append(kwargs)
            if len(calls) == 1:
                return {"choices": [{"message": {"content": "{"}}], "_finish_reason": "length"}
            return {
                "choices": [{"message": {"content": json.dumps({
                    "status": "accepted",
                    "has_more": False,
                    "row_definition": "one mixture x duration",
                    "observations": [{
                        "id": "M1",
                        "descriptor": "M1 at one year",
                        "evidence": {"kind": "table", "label": "Table 2", "locator": "row M1"},
                    }],
                })}}],
                "_finish_reason": "stop",
            }

        manifest = run_observation_manifest_phase(
            pdf_text="Table 2 reports row M1 at one year.",
            instructions="one row per mixture and duration",
            expected_count=1,
            row_definition="one mixture x duration",
            llm_call_fn=fake_llm,
            max_retries=1,
        )
        self.assertTrue(manifest.complete)
        self.assertEqual(len(calls), 2)
        self.assertTrue(calls[1]["cache_write_only"])

    def test_overlapping_window_aliases_with_different_declared_ids_are_collapsed(self):
        marker = "UNIQUE LOCATOR M1 ONE YEAR"
        source = ("a" * 9_000) + marker + ("b" * 9_000)
        old_window = os.environ.get("OBSERVATION_MANIFEST_WINDOW_CHARS")
        old_overlap = os.environ.get("OBSERVATION_MANIFEST_WINDOW_OVERLAP_CHARS")
        os.environ["OBSERVATION_MANIFEST_WINDOW_CHARS"] = "10000"
        os.environ["OBSERVATION_MANIFEST_WINDOW_OVERLAP_CHARS"] = "2000"
        calls = []

        def fake_llm(**kwargs):
            calls.append(kwargs["user_prompt"])
            if "SOURCE WINDOW 3 OF" in kwargs["user_prompt"]:
                observations = []
            else:
                declared_id = "M1-1y" if "SOURCE WINDOW 1 OF" in kwargs["user_prompt"] else "row-1"
                observations = [{
                    "id": declared_id,
                    "descriptor": "M1 at one year",
                    "dimensions": {"mixture": "M1", "duration": "1 year"},
                    "evidence": {"kind": "table", "locator": marker},
                }]
            return {
                "choices": [{"message": {"content": json.dumps({
                    "status": "accepted",
                    "has_more": False,
                    "row_definition": "one mixture x duration",
                    "observations": observations,
                })}}],
                "_finish_reason": "stop",
            }

        try:
            manifest = run_observation_manifest_phase(
                pdf_text=source,
                instructions="one row per mixture and duration",
                expected_count=1,
                row_definition="one mixture x duration",
                llm_call_fn=fake_llm,
            )
        finally:
            if old_window is None:
                os.environ.pop("OBSERVATION_MANIFEST_WINDOW_CHARS", None)
            else:
                os.environ["OBSERVATION_MANIFEST_WINDOW_CHARS"] = old_window
            if old_overlap is None:
                os.environ.pop("OBSERVATION_MANIFEST_WINDOW_OVERLAP_CHARS", None)
            else:
                os.environ["OBSERVATION_MANIFEST_WINDOW_OVERLAP_CHARS"] = old_overlap

        self.assertEqual(len(calls), 3)
        self.assertEqual(manifest.manifest_count, 1)
        self.assertTrue(manifest.complete)
        self.assertTrue(
            any(issue.startswith("MANIFEST_OVERLAP_ALIAS_COLLAPSED:") for issue in manifest.issues)
        )

    def test_executable_scope_contract_excludes_only_explicit_violations(self):
        source = "Table 1 row control and Table 1 row coated report paired targets."

        def fake_llm(**kwargs):
            observations = []
            for row_id, treatment in (("control", "untreated"), ("coated", "coated")):
                observations.append(
                    {
                        "id": row_id,
                        "descriptor": f"M1 {row_id}",
                        "dimensions": {
                            "mixture_id": "M1",
                            "exposure_zone": "tidal",
                            "duration_id": "5 years",
                            "profile_id": row_id,
                        },
                        "scope": {
                            "surface_treatment": [treatment],
                            "binder_constituents": ["portland_cement", "fly_ash"],
                            "nominal_exposure_years": [5],
                        },
                        "evidence": {
                            "kind": "table",
                            "locator": f"Table 1 row {row_id}",
                        },
                        "target_availability": {"Cs": "reported", "D": "reported"},
                    }
                )
            return {
                "choices": [{"message": {"content": json.dumps({
                    "status": "accepted",
                    "has_more": False,
                    "row_definition": "one profile",
                    "observations": observations,
                })}}],
                "_finish_reason": "stop",
            }

        manifest = run_observation_manifest_phase(
            pdf_text=source,
            instructions=(
                "EXTRACTION_MODE: evidence_routed\n"
                "RECONSTRUCTION_METHOD: fick_1d_erfc\n"
                "TARGET_FIELDS: Cs,D\n"
                "IDENTITY_REQUIRED_DIMENSIONS=mixture_id,exposure_zone,duration_id,profile_id\n"
                'SCOPE_CONTRACT_JSON={"surface_treatment":{"allowed":["untreated"]},'
                '"binder_constituents":{"allowed_subset":["portland_cement","fly_ash"]},'
                '"nominal_exposure_years":{"min":1}}'
            ),
            expected_count=2,
            row_definition="one profile",
            llm_call_fn=fake_llm,
            target_fields=["Cs", "D"],
        )
        self.assertEqual(manifest.raw_observation_count, 2)
        self.assertEqual(manifest.manifest_count, 1)
        self.assertEqual(manifest.scope_excluded_count, 1)
        self.assertEqual(manifest.scope_unresolved_count, 0)

    def test_multi_value_numeric_scope_is_unresolved(self):
        source = "Table 1 row control reports paired targets at one and five years."

        def fake_llm(**kwargs):
            return {
                "choices": [{"message": {"content": json.dumps({
                    "status": "accepted",
                    "has_more": False,
                    "row_definition": "one profile",
                    "observations": [{
                        "id": "control",
                        "descriptor": "M1 control",
                        "dimensions": {
                            "mixture_id": "M1",
                            "exposure_zone": "tidal",
                            "duration_id": "1 and 5 years",
                            "profile_id": "control",
                        },
                        "scope": {"nominal_exposure_years": [1, 5]},
                        "evidence": {
                            "kind": "table",
                            "locator": "Table 1 row control",
                        },
                        "target_availability": {"Cs": "reported", "D": "reported"},
                    }],
                })}}],
                "_finish_reason": "stop",
            }

        manifest = run_observation_manifest_phase(
            pdf_text=source,
            instructions=(
                "EXTRACTION_MODE: evidence_routed\n"
                "RECONSTRUCTION_METHOD: fick_1d_erfc\n"
                "TARGET_FIELDS: Cs,D\n"
                "IDENTITY_REQUIRED_DIMENSIONS=mixture_id,exposure_zone,duration_id,profile_id\n"
                'SCOPE_CONTRACT_JSON={"nominal_exposure_years":{"min":1}}'
            ),
            expected_count=1,
            row_definition="one profile",
            llm_call_fn=fake_llm,
            target_fields=["Cs", "D"],
        )
        self.assertEqual(manifest.manifest_count, 0)
        self.assertEqual(manifest.scope_excluded_count, 0)
        self.assertEqual(manifest.scope_unresolved_count, 1)
        self.assertTrue(any(issue.startswith("SCOPE_VALUE_MISSING:") for issue in manifest.issues))

    def test_partial_manifest_never_shrinks_full_counter_plan(self):
        result = SimpleNamespace(
            winner_count=30,
            row_descriptions=[observation("obs_only") for _ in range(5)],
            manifest_status="partial",
            manifest_count=5,
            manifest_issues=["MANIFEST_COUNT_MISMATCH:expected=30,actual=5"],
            manifest_grounded_count=5,
            manifest_coverage_complete=True,
            manifest_source_chars=1000,
            manifest_chars_analyzed=1000,
            manifest_response_truncated=False,
        )
        plan = resolve_observation_plan(result)
        self.assertEqual(plan["planned_rows"], 30)
        self.assertEqual(plan["controlled_specs"], [])
        self.assertFalse(plan["manifest_ready"])

    def test_full_grounded_manifest_can_revise_blind_counter_hypothesis(self):
        specs = [observation(f"obs_{index}", f"mix {index}") for index in range(7)]
        result = SimpleNamespace(
            winner_count=5,
            row_descriptions=specs,
            manifest_status="partial",
            manifest_count=7,
            manifest_issues=["MANIFEST_COUNT_MISMATCH:expected=5,actual=7"],
            manifest_grounded_count=7,
            manifest_coverage_complete=True,
            manifest_source_chars=1000,
            manifest_chars_analyzed=1000,
            manifest_response_truncated=False,
        )
        plan = resolve_observation_plan(result, allow_grounded_count_revision=True)
        self.assertTrue(plan["manifest_ready"])
        self.assertTrue(plan["counter_revised"])
        self.assertEqual(plan["planned_rows"], 7)
        self.assertEqual(len(plan["controlled_specs"]), 7)

    def test_fully_accounted_scope_and_alias_controls_can_revise_count_downward(self):
        specs = [observation("obs_1"), observation("obs_2", "M2 at one year")]
        result = SimpleNamespace(
            winner_count=7,
            row_descriptions=specs,
            manifest_status="partial",
            manifest_count=2,
            manifest_issues=[
                "MANIFEST_COUNT_MISMATCH:expected=7,actual=2",
                "MANIFEST_IDENTITY_ALIASES_COLLAPSED:count=3",
                "OUT_OF_SCOPE_OBSERVATION_EXCLUDED:declared_id=x,fields=treatment",
            ],
            manifest_grounded_count=2,
            manifest_coverage_complete=True,
            manifest_source_chars=1000,
            manifest_chars_analyzed=1000,
            manifest_response_truncated=False,
            manifest_raw_observation_count=7,
            manifest_identity_aliases_collapsed=3,
            manifest_scope_excluded_count=2,
            manifest_scope_unresolved_count=0,
        )
        plan = resolve_observation_plan(result, allow_grounded_count_revision=True)
        self.assertTrue(plan["manifest_ready"])
        self.assertEqual(plan["planned_rows"], 2)
        self.assertEqual(plan["revision_direction"], "down")

    def test_unresolved_scope_blocks_downward_revision(self):
        specs = [observation("obs_1"), observation("obs_2", "M2 at one year")]
        result = SimpleNamespace(
            winner_count=3,
            row_descriptions=specs,
            manifest_status="partial",
            manifest_count=2,
            manifest_issues=[
                "MANIFEST_COUNT_MISMATCH:expected=3,actual=2",
                "SCOPE_VALUE_MISSING:declared_id=x,fields=treatment",
            ],
            manifest_grounded_count=2,
            manifest_coverage_complete=True,
            manifest_source_chars=1000,
            manifest_chars_analyzed=1000,
            manifest_response_truncated=False,
            manifest_raw_observation_count=3,
            manifest_identity_aliases_collapsed=0,
            manifest_scope_excluded_count=0,
            manifest_scope_unresolved_count=1,
        )
        plan = resolve_observation_plan(result, allow_grounded_count_revision=True)
        self.assertFalse(plan["manifest_ready"])

    def test_ground_truth_oracle_count_is_never_revised_by_manifest(self):
        specs = [observation(f"obs_{index}", f"mix {index}") for index in range(7)]
        result = SimpleNamespace(
            winner_count=5,
            row_descriptions=specs,
            manifest_status="partial",
            manifest_count=7,
            manifest_issues=["MANIFEST_COUNT_MISMATCH:expected=5,actual=7"],
            manifest_grounded_count=7,
            manifest_coverage_complete=True,
            manifest_source_chars=1000,
            manifest_chars_analyzed=1000,
            manifest_response_truncated=False,
        )
        plan = resolve_observation_plan(result, allow_grounded_count_revision=False)
        self.assertFalse(plan["manifest_ready"])
        self.assertFalse(plan["counter_revised"])
        self.assertEqual(plan["planned_rows"], 5)
        self.assertEqual(plan["controlled_specs"], [])

    def test_grounded_count_revision_is_blocked_by_manifest_quality_issue(self):
        specs = [observation(f"obs_{index}", f"mix {index}") for index in range(7)]
        result = SimpleNamespace(
            winner_count=5,
            row_descriptions=specs,
            manifest_status="partial",
            manifest_count=7,
            manifest_issues=[
                "MANIFEST_COUNT_MISMATCH:expected=5,actual=7",
                "REPEATED_MANIFEST_SIGNATURE:obs_a,obs_b",
            ],
            manifest_grounded_count=7,
            manifest_coverage_complete=True,
            manifest_source_chars=1000,
            manifest_chars_analyzed=1000,
            manifest_response_truncated=False,
        )
        plan = resolve_observation_plan(result, allow_grounded_count_revision=True)
        self.assertFalse(plan["manifest_ready"])
        self.assertFalse(plan["counter_revised"])
        self.assertEqual(plan["planned_rows"], 5)

    def test_partial_manifest_never_invents_placeholders(self):
        response = json.dumps(
            {
                "status": "accepted",
                "observations": [
                    {"descriptor": "only located row", "evidence": "Table 1 row 1"}
                ],
            }
        )
        manifest = parse_observation_manifest(response, expected_count=3)
        self.assertEqual(manifest.status, "partial")
        self.assertEqual(manifest.manifest_count, 1)
        self.assertIn("MANIFEST_COUNT_MISMATCH:expected=3,actual=1", manifest.issues)

    def test_repeated_evidence_aliases_are_collapsed(self):
        item = {
            "descriptor": "physical replicate",
            "dimensions": {"mixture": "M1", "age": 28},
            "evidence": {"kind": "table", "locator": "Table 1 row M1"},
        }
        manifest = parse_observation_manifest(
            json.dumps({"status": "accepted", "observations": [item, item]}),
            expected_count=2,
        )
        self.assertEqual(manifest.manifest_count, 1)
        self.assertEqual(manifest.identity_aliases_collapsed, 1)
        self.assertTrue(
            any(
                issue.startswith("MANIFEST_IDENTITY_ALIASES_COLLAPSED:")
                for issue in manifest.issues
            )
        )

    def test_explicit_replicate_dimension_preserves_distinct_observations(self):
        base = {
            "descriptor": "physical replicate",
            "dimensions": {"mixture": "M1", "age": 28, "replicate": 1},
            "evidence": {"kind": "table", "locator": "Table 1 row M1 replicate 1"},
        }
        second = json.loads(json.dumps(base))
        second["dimensions"]["replicate"] = 2
        second["evidence"]["locator"] = "Table 1 row M1 replicate 2"
        manifest = parse_observation_manifest(
            json.dumps({"status": "accepted", "observations": [base, second]}),
            expected_count=2,
        )
        self.assertEqual(manifest.manifest_count, 2)
        self.assertEqual(manifest.identity_aliases_collapsed, 0)


class CardinalityRecoveryTests(unittest.TestCase):
    def setUp(self):
        self.specs = [observation("obs_000001"), observation("obs_000002", "M1 at five years")]

    def test_exact_manifest_mapping_is_complete(self):
        rows = [
            {"__observation_id": "obs_000001", "Cs": 0.3},
            {"__observation_id": "obs_000002", "Cs": 0.5},
        ]
        result = reconcile_manifest_rows(rows, self.specs)
        self.assertTrue(result.summary["cardinality_complete"])
        self.assertEqual(result.missing_observation_ids, [])

    def test_positional_mapping_is_disabled_by_default(self):
        full = reconcile_manifest_rows([{"Cs": 0.3}, {"Cs": 0.5}], self.specs)
        self.assertFalse(full.summary["positional_mapping_applied"])
        self.assertFalse(full.summary["cardinality_complete"])
        self.assertEqual(len(full.rows), 0)
        self.assertEqual(len(full.review_rows), 2)
        self.assertEqual(len(full.all_rows), 2)

        partial = reconcile_manifest_rows([{"Cs": 0.3}], self.specs)
        self.assertFalse(partial.summary["positional_mapping_applied"])
        self.assertFalse(partial.summary["cardinality_complete"])
        self.assertEqual(partial.missing_observation_ids, ["obs_000001", "obs_000002"])

    def test_opt_in_positional_mapping_remains_review_only(self):
        result = reconcile_manifest_rows(
            [{"Cs": 0.3}, {"Cs": 0.5}],
            self.specs,
            allow_full_positional_mapping=True,
        )
        self.assertTrue(result.summary["positional_mapping_applied"])
        self.assertFalse(result.summary["identity_verified"])
        self.assertFalse(result.summary["cardinality_complete"])
        self.assertEqual(len(result.rows), 0)
        self.assertEqual(len(result.review_rows), 2)

    def test_ambiguous_rows_are_preserved_and_flagged(self):
        rows = [
            {"__observation_id": "obs_000001", "Cs": 0.3},
            {"__observation_id": "obs_000001", "Cs": 0.4},
            {"Cs": 0.5},
        ]
        result = reconcile_manifest_rows(rows, self.specs)
        self.assertEqual(len(result.rows), 0)
        self.assertEqual(len(result.review_rows), 3)
        self.assertEqual(result.all_rows, rows)
        self.assertEqual(result.summary["raw_rows_preserved"], 3)
        self.assertEqual(result.duplicate_observation_ids, ["obs_000001"])
        self.assertFalse(result.summary["cardinality_complete"])

        with tempfile.TemporaryDirectory() as directory:
            write_cardinality_artifacts(result, directory, "study")
            self.assertTrue(os.path.isfile(os.path.join(directory, "study_cardinality.json")))
            self.assertTrue(
                os.path.isfile(os.path.join(directory, "study_cardinality_review_rows.json"))
            )


class AuditLayerTests(unittest.TestCase):
    def setUp(self):
        self.specs = [observation("obs_000001"), observation("obs_000002", "M1 at five years")]

    def test_durability_expert_is_read_only_and_reports_omissions(self):
        rows = [{"__observation_id": "obs_000001", "Cs": 0.3, "D": None}]
        original = [dict(row) for row in rows]
        report = DurabilityExpert().review("study.pdf", rows, self.specs, ["Cs", "D"])
        self.assertEqual(rows, original)
        codes = {issue["code"] for issue in report["issues"]}
        self.assertIn("MANIFEST_OBSERVATIONS_MISSING", codes)
        self.assertIn("TARGET_INCOMPLETE", codes)
        self.assertEqual(report["authority"], "report-only; no row mutation, imputation, rejection, or deletion")

    def test_durability_expert_applies_only_configured_physical_bounds(self):
        rows = [
            {
                "__observation_id": "obs_000001",
                "Cs": -0.1,
                "D": 1.0,
            }
        ]
        profile = {"name": "test", "version": "1", "numeric_bounds": {"Cs": {"min": 0}}}
        report = DurabilityExpert(profile).review("study.pdf", rows, self.specs[:1], ["Cs", "D"])
        bound_issues = [issue for issue in report["issues"] if issue["code"] == "CONFIGURED_PHYSICAL_BOUND"]
        self.assertEqual(len(bound_issues), 1)
        self.assertIn("'Cs'", bound_issues[0]["message"])

    def test_evidence_graph_links_observation_to_reconstructed_row(self):
        rows = [{"__observation_id": "obs_000001", "__provenance_class": "direct_table"}]
        graph = build_evidence_graph("study.pdf", self.specs, rows)
        edge_types = {edge["type"] for edge in graph["edges"]}
        self.assertIn("SUPPORTS", edge_types)
        self.assertIn("POPULATED_AS", edge_types)
        self.assertEqual(graph["summary"]["row_count"], 1)

    def test_constrained_prompt_names_every_manifest_observation(self):
        schema = {"fields": [{"name": "Cs", "type": "number"}, {"name": "D", "type": "number"}]}
        prompt = synthesize_constrained_extraction_prompt(
            schema,
            "Extract chloride field observations.",
            "Source content",
            row_count=2,
            row_descriptions=self.specs,
        )
        self.assertIn("Observation obs_000001", prompt)
        self.assertIn("Observation obs_000002", prompt)
        self.assertIn("reserved metadata key '__observation_id'", prompt)

    def test_evidence_window_prefers_specific_late_locator_over_early_label(self):
        locator = "row M1 chloride exposure five years"
        source = "Table 2 appears in the introduction. " + ("filler " * 35_000) + locator
        selected = _evidence_focused_content(
            source,
            [{
                "id": "obs-late",
                "evidence": [{
                    "label": "Table 2",
                    "locator": locator,
                    "source_verified": True,
                }],
            }],
            max_chars=5_000,
            context_chars=800,
        )
        self.assertIn(locator, selected)
        self.assertIn("OBSERVATIONS obs-late", selected)

    def test_evidence_window_ranks_locator_across_separate_evidence_objects(self):
        locator = "row Z99 unique values"
        source = "Table 2 appears early. " + ("filler " * 35_000) + locator
        audit = {}
        selected = _evidence_focused_content(
            source,
            [{
                "id": "obs-z99",
                "evidence": [
                    {"label": "Table 2", "source_verified": True},
                    {"locator": locator, "source_verified": True},
                ],
            }],
            max_chars=5_000,
            context_chars=800,
            audit_out=audit,
        )
        self.assertIn(locator, selected)
        self.assertTrue(audit["complete"])
        self.assertEqual(["obs-z99"], audit["emitted_observation_ids"])

    def test_evidence_window_budget_exhaustion_is_explicit(self):
        source = ("alpha " * 20_000) + "locator one" + (" beta" * 20_000) + "locator two"
        audit = {}
        selected = _evidence_focused_content(
            source,
            [
                {
                    "id": "obs-one",
                    "evidence": [{"locator": "locator one", "source_verified": True}],
                },
                {
                    "id": "obs-two",
                    "evidence": [{"locator": "locator two", "source_verified": True}],
                },
            ],
            max_chars=300,
            context_chars=100,
            audit_out=audit,
        )
        self.assertIn("evidence range budget exhausted", selected)
        self.assertTrue("obs-one" in selected or "obs-two" in selected)
        self.assertFalse(audit["complete"])
        self.assertTrue(audit["omitted_observation_ids"])

    def test_incomplete_windowing_audit_forces_structured_review_flags(self):
        audits = []
        flags = []
        record_evidence_windowing_audit(
            {
                "complete": False,
                "unresolved_observation_ids": ["obs-a"],
                "omitted_observation_ids": ["obs-b"],
            },
            audits,
            flags,
            stage="test",
        )
        self.assertEqual("test", audits[0]["stage"])
        self.assertIn("SOURCE_EVIDENCE_WINDOWS_UNRESOLVED", flags)
        self.assertIn("SOURCE_EVIDENCE_WINDOWS_OMITTED", flags)
        self.assertIn("SOURCE_EVIDENCE_WINDOWING_REVIEW_REQUIRED", flags)


class ControlledPipelineRegressionTests(unittest.TestCase):
    def test_same_mix_different_duration_and_targets_survive_full_pipeline(self):
        source = (
            "Table 2 row M1 reports one year Cs and D. "
            "Table 2 row M1-5 reports five years Cs and D."
        )
        manifest = parse_observation_manifest(
            json.dumps({
                "status": "accepted",
                "row_definition": "one mixture x exposure duration",
                "observations": [
                    {
                        "id": "M1-1y",
                        "descriptor": "M1 at one year",
                        "dimensions": {"mixture": "M1", "duration": "1 year"},
                        "evidence": {"kind": "table", "locator": "Table 2 row M1"},
                    },
                    {
                        "id": "M1-5y",
                        "descriptor": "M1 at five years",
                        "dimensions": {"mixture": "M1", "duration": "5 years"},
                        "evidence": {"kind": "table", "locator": "Table 2 row M1-5"},
                    },
                ],
            }),
            expected_count=2,
            source_text=source,
            require_verified_evidence=True,
        )
        self.assertTrue(manifest.complete)
        specs = [item.to_dict() for item in manifest.observations]
        rows = [
            {
                "mix": "M1", "duration": 1, "Cs": 0.35, "D": 9.5e-12,
                "__observation_id": specs[0]["id"], "__source": "study.pdf",
            },
            {
                "mix": "M1", "duration": 5, "Cs": 0.52, "D": 7.1e-12,
                "__observation_id": specs[1]["id"], "__source": "study.pdf",
            },
        ]
        reconciliation = reconcile_manifest_rows(rows, specs)
        self.assertTrue(reconciliation.summary["cardinality_complete"])
        integrity = scan_rows(
            reconciliation.rows,
            ["mix", "duration", "Cs", "D"],
            input_fields=["mix", "duration"],
            target_fields=["Cs", "D"],
        )
        self.assertEqual(len(integrity.rows), 2)
        self.assertEqual(integrity.summary["exact_duplicates_removed"], 0)

if __name__ == "__main__":
    unittest.main()
