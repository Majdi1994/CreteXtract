"""Regression tests for the feature-flagged heterogeneous evidence router."""

import json
import os
import tempfile
import unittest

from evidence_router import (
    ROUTE_AWAITING_SUPPLEMENTARY,
    ROUTE_DIRECT_FIGURE,
    ROUTE_PROFILE_RECONSTRUCTION,
    ROUTE_TABLE_REPORTED,
    build_evidence_routing_plan,
    discover_supplementary_sources,
    enforce_primary_route_boundaries,
    select_routed_observations,
    write_evidence_routing_artifacts,
)


def make_spec(
    observation_id="obs_1",
    *,
    kind="table",
    availability=None,
    locator="Table 2 row M1",
):
    return {
        "id": observation_id,
        "desc": "M1 at one year",
        "dimensions": {"mixture": "M1", "age": "1 year"},
        "evidence": [
            {
                "kind": kind,
                "label": "Table 2" if kind == "table" else "Figure 2",
                "locator": locator,
                "source_verified": True,
            }
        ],
        "target_availability": availability or {"Cs": "reported", "D": "reported"},
    }


class EvidenceRouterTests(unittest.TestCase):
    def test_source_reported_complete_table_writes_explicit_figure_skip(self):
        specs = [make_spec(availability={"Cs": "reported", "D": "reported"})]
        rows = [{"__observation_id": "obs_1", "Cs": 0.6, "D": 3.2e-12}]
        plan = build_evidence_routing_plan(
            source_name="study.pdf",
            source_text="Table 2 reports Cs and D.",
            observation_specs=specs,
            rows=rows,
            target_fields=["Cs", "D"],
            extraction_mode="source_reported",
        )
        self.assertTrue(plan["summary"]["figure_processing_skipped"])
        self.assertEqual(
            plan["summary"]["figure_processing_skip_reason"],
            "all_declared_targets_complete",
        )
        with tempfile.TemporaryDirectory() as directory:
            paths = write_evidence_routing_artifacts(plan, directory, "study_pre_recovery")
            with open(paths["routing"], "r", encoding="utf-8") as handle:
                saved = json.load(handle)
        self.assertTrue(saved["summary"]["figure_processing_skipped"])
        self.assertEqual(saved["queues"]["direct_figure_observation_ids"], [])
        self.assertEqual(saved["queues"]["profile_reconstruction_observation_ids"], [])

    def test_complete_table_observation_skips_all_figure_processing(self):
        specs = [make_spec(availability={"Cs": "figure_only", "D": "derived"})]
        rows = [{"__observation_id": "obs_1", "Cs": 0.6, "D": 3.2e-12}]
        plan = build_evidence_routing_plan(
            source_name="study.pdf",
            source_text="Table 2 reports Cs and D.",
            observation_specs=specs,
            rows=rows,
            target_fields=["Cs", "D"],
            extraction_mode="profile_reconstruction",
        )
        self.assertTrue(plan["summary"]["figure_processing_skipped"])
        self.assertEqual(
            plan["summary"]["figure_processing_skip_reason"],
            "all_declared_targets_complete",
        )
        self.assertEqual(plan["queues"]["direct_figure_observation_ids"], [])
        self.assertEqual(plan["queues"]["profile_reconstruction_observation_ids"], [])
        self.assertEqual(plan["summary"]["avoided_direct_figure_candidates"], 1)
        self.assertEqual(plan["summary"]["avoided_profile_reconstruction_candidates"], 1)
        target_routes = plan["decisions"][0]["target_routes"]
        self.assertTrue(all(item["route"] == ROUTE_TABLE_REPORTED for item in target_routes.values()))

    def test_missing_figure_only_target_enters_direct_figure_queue(self):
        specs = [make_spec(kind="figure", availability={"Cs": "figure_only", "D": "reported"})]
        rows = [{"__observation_id": "obs_1", "Cs": None, "D": 3.2e-12}]
        plan = build_evidence_routing_plan(
            source_name="study.pdf",
            source_text="Figure 2 reports Cs.",
            observation_specs=specs,
            rows=rows,
            target_fields=["Cs", "D"],
        )
        self.assertEqual(plan["queues"]["direct_figure_observation_ids"], ["obs_1"])
        self.assertEqual(
            plan["decisions"][0]["target_routes"]["Cs"]["route"],
            ROUTE_DIRECT_FIGURE,
        )

    def test_derived_target_requires_explicit_profile_mode(self):
        specs = [make_spec(kind="figure", availability={"Cs": "derived", "D": "derived"})]
        rows = [{"__observation_id": "obs_1", "Cs": None, "D": None}]
        allowed = build_evidence_routing_plan(
            source_name="study.pdf",
            source_text="Figure 1 contains profiles.",
            observation_specs=specs,
            rows=rows,
            target_fields=["Cs", "D"],
            extraction_mode="profile_reconstruction",
        )
        blocked = build_evidence_routing_plan(
            source_name="study.pdf",
            source_text="Figure 1 contains profiles.",
            observation_specs=specs,
            rows=rows,
            target_fields=["Cs", "D"],
            extraction_mode="source_reported",
        )
        self.assertEqual(allowed["queues"]["profile_reconstruction_observation_ids"], ["obs_1"])
        self.assertEqual(blocked["queues"]["profile_reconstruction_observation_ids"], [])
        self.assertEqual(
            allowed["decisions"][0]["target_routes"]["D"]["route"],
            ROUTE_PROFILE_RECONSTRUCTION,
        )

    def test_evidence_routed_mode_authorizes_profile_queue(self):
        specs = [make_spec(kind="figure", availability={"Cs": "derived", "D": "derived"})]
        rows = [{"__observation_id": "obs_1", "Cs": None, "D": None}]
        plan = build_evidence_routing_plan(
            source_name="study.pdf",
            source_text="Figure 1 contains the experimental profiles.",
            observation_specs=specs,
            rows=rows,
            target_fields=["Cs", "D"],
            extraction_mode="evidence_routed",
        )
        self.assertEqual(plan["queues"]["profile_reconstruction_observation_ids"], ["obs_1"])
        self.assertTrue(
            all(
                item["route"] == ROUTE_PROFILE_RECONSTRUCTION
                for item in plan["decisions"][0]["target_routes"].values()
            )
        )

    def test_evidence_routed_primary_call_cannot_bypass_recovery_routes(self):
        specs = [
            make_spec(
                "obs_1",
                kind="figure",
                availability={"Cs": "figure_only", "D": "derived"},
            )
        ]
        rows = [{"__observation_id": "obs_1", "Cs": 0.44, "D": 2.1e-12}]
        sanitized, audit = enforce_primary_route_boundaries(
            rows=rows,
            observation_specs=specs,
            target_fields=["Cs", "D"],
            extraction_mode="evidence_routed",
        )
        self.assertIsNone(sanitized[0]["Cs"])
        self.assertIsNone(sanitized[0]["D"])
        self.assertEqual(audit["rejected_cell_count"], 2)
        plan = build_evidence_routing_plan(
            source_name="study.pdf",
            source_text="Figure 2 reports the profile.",
            observation_specs=specs,
            rows=sanitized,
            target_fields=["Cs", "D"],
            extraction_mode="evidence_routed",
        )
        self.assertEqual(plan["queues"]["direct_figure_observation_ids"], ["obs_1"])
        self.assertEqual(plan["queues"]["profile_reconstruction_observation_ids"], ["obs_1"])

    def test_primary_llm_cannot_self_declare_recovery_provenance(self):
        specs = [
            make_spec(
                "obs_1",
                kind="figure",
                availability={"Cs": "figure_only", "D": "derived"},
            )
        ]
        rows = [{
            "__observation_id": "obs_1",
            "__target_provenance": {
                "Cs": "direct_figure_reported",
                "D": "profile_reconstructed",
            },
            "Cs": 0.44,
            "D": 2.1e-12,
        }]
        sanitized, audit = enforce_primary_route_boundaries(
            rows=rows,
            observation_specs=specs,
            target_fields=["Cs", "D"],
            extraction_mode="evidence_routed",
        )
        self.assertIsNone(sanitized[0]["Cs"])
        self.assertIsNone(sanitized[0]["D"])
        self.assertNotIn("__target_provenance", sanitized[0])
        self.assertEqual(audit["rejected_cell_count"], 2)

    def test_supplementary_reference_is_reported_without_guessing(self):
        text = (
            "Supporting information is available as chloride_profiles.xlsx at "
            "https://example.org/files/chloride_profiles.xlsx and DOI 10.1234/example.15."
        )
        references = discover_supplementary_sources(text)
        self.assertEqual(len(references), 1)
        self.assertEqual(references[0]["doi"], "10.1234/example.15")
        self.assertEqual(references[0]["filename"], "chloride_profiles.xlsx")
        self.assertTrue(references[0]["actionable_reference"])

        specs = [
            make_spec(
                kind="supplement",
                availability={"Cs": "reported", "D": "reported"},
                locator="supporting information chloride_profiles.xlsx",
            )
        ]
        rows = [{"__observation_id": "obs_1", "Cs": None, "D": None}]
        plan = build_evidence_routing_plan(
            source_name="study.pdf",
            source_text=text,
            observation_specs=specs,
            rows=rows,
            target_fields=["Cs", "D"],
        )
        self.assertEqual(plan["queues"]["awaiting_supplementary_observation_ids"], ["obs_1"])
        self.assertEqual(
            plan["decisions"][0]["target_routes"]["Cs"]["route"],
            ROUTE_AWAITING_SUPPLEMENTARY,
        )

    def test_supplementary_mention_without_reference_stays_non_actionable(self):
        references = discover_supplementary_sources(
            "The complete measurements are provided in the supplementary information."
        )
        self.assertEqual(references, [])

    def test_supplementary_cementing_material_is_not_a_file_reference(self):
        references = discover_supplementary_sources(
            "Fly ash and slag are supplementary cementing materials used in concrete."
        )
        self.assertEqual(references, [])

    def test_post_recovery_route_preserves_target_level_reconstruction_provenance(self):
        spec = make_spec(
            kind="figure",
            availability={"Cs": "derived", "D": "derived"},
            locator="Figure 5, PC series",
        )
        spec["evidence"].append(
            {
                "kind": "text",
                "label": "Methods",
                "locator": "profile sampling description",
                "source_verified": True,
            }
        )
        rows = [
            {
                "__observation_id": "obs_1",
                "__provenance_class": "direct_text",
                "__target_provenance": {
                    "Cs": "profile_reconstructed",
                    "D": "profile_reconstructed",
                },
                "Cs": 0.59,
                "D": 4.9e-13,
            }
        ]
        plan = build_evidence_routing_plan(
            source_name="study.pdf",
            source_text="Figure 5 reports the experimental chloride profile.",
            observation_specs=[spec],
            rows=rows,
            target_fields=["Cs", "D"],
            extraction_mode="profile_reconstruction",
            phase="post_recovery",
        )
        routes = plan["decisions"][0]["target_routes"]
        self.assertEqual(routes["Cs"]["route"], ROUTE_PROFILE_RECONSTRUCTION)
        self.assertEqual(routes["D"]["route"], ROUTE_PROFILE_RECONSTRUCTION)
        self.assertEqual(plan["queues"]["profile_reconstruction_observation_ids"], [])

    def test_duplicate_observation_identity_blocks_expensive_processing(self):
        specs = [make_spec(kind="figure", availability={"Cs": "figure_only", "D": "figure_only"})]
        rows = [
            {"__observation_id": "obs_1", "Cs": None, "D": None},
            {"__observation_id": "obs_1", "Cs": None, "D": None},
        ]
        plan = build_evidence_routing_plan(
            source_name="study.pdf",
            source_text="Figure 2 reports values.",
            observation_specs=specs,
            rows=rows,
            target_fields=["Cs", "D"],
        )
        self.assertEqual(plan["queues"]["direct_figure_observation_ids"], [])
        self.assertEqual(plan["queues"]["unresolved_observation_ids"], ["obs_1"])
        self.assertEqual(plan["decisions"][0]["row_identity_status"], "ambiguous")

    def test_mixed_provenance_routes_only_the_missing_target(self):
        spec = make_spec(
            availability={"Cs": "reported", "D": "figure_only"},
        )
        spec["evidence"].append(
            {"kind": "figure", "label": "Figure 3", "locator": "D at one year", "source_verified": True}
        )
        rows = [{"__observation_id": "obs_1", "Cs": 0.7, "D": None}]
        plan = build_evidence_routing_plan(
            source_name="study.pdf",
            source_text="Table 2 gives Cs. Figure 3 gives D.",
            observation_specs=[spec],
            rows=rows,
            target_fields=["Cs", "D"],
        )
        routes = plan["decisions"][0]["target_routes"]
        self.assertEqual(routes["Cs"]["route"], ROUTE_TABLE_REPORTED)
        self.assertEqual(routes["D"]["route"], ROUTE_DIRECT_FIGURE)
        self.assertEqual(plan["queues"]["direct_figure_observation_ids"], ["obs_1"])

    def test_selection_preserves_manifest_order_and_sidecars_are_valid(self):
        specs = [
            make_spec("obs_2", kind="figure", availability={"Cs": "figure_only"}),
            make_spec("obs_1", kind="figure", availability={"Cs": "figure_only"}),
        ]
        rows = [
            {"__observation_id": "obs_1", "Cs": None},
            {"__observation_id": "obs_2", "Cs": None},
        ]
        plan = build_evidence_routing_plan(
            source_name="study.pdf",
            source_text="Figure 2 reports Cs.",
            observation_specs=specs,
            rows=rows,
            target_fields=["Cs"],
        )
        selected = select_routed_observations(
            specs, plan, "direct_figure_observation_ids"
        )
        self.assertEqual([item["id"] for item in selected], ["obs_2", "obs_1"])
        with tempfile.TemporaryDirectory() as directory:
            paths = write_evidence_routing_artifacts(plan, directory, "study")
            self.assertTrue(os.path.isfile(paths["routing"]))
            self.assertTrue(os.path.isfile(paths["supplementary"]))
            with open(paths["routing"], "r", encoding="utf-8") as handle:
                self.assertEqual(json.load(handle)["source"], "study.pdf")


if __name__ == "__main__":
    unittest.main()
