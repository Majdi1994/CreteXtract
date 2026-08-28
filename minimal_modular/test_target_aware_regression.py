"""Regression tests for target-aware cardinality and validation semantics."""

import pathlib
import json
import sys
import types
import unittest

import pandas as pd

from observation_manifest import (
    build_observation_manifest_prompt,
    manifest_incomplete_quality_flag,
    parse_observation_manifest,
    resolve_observation_plan,
    reconstruction_is_authorized,
    resolve_extraction_mode,
    resolve_scope_contract,
)
from row_counter import (
    RowCountingConfig,
    build_row_counting_prompt,
    extract_counting_rules,
    run_row_counting_phase,
)
from prompt_builder import (
    synthesize_constrained_extraction_prompt,
    synthesize_extraction_prompt,
)
from row_integrity import (
    parse_integrity_policy,
    parse_schema_role_directives,
    scan_rows,
)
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
    def test_scoped_counter_requires_executable_candidate_accounting(self):
        instructions = (
            "EXTRACTION_MODE: evidence_routed\n"
            "SCOPE_CONTRACT_JSON={\"aggregate_class\":{\"allowed\":[\"normal_weight\"]}}"
        )
        prompt = build_row_counting_prompt(
            instructions,
            "Table 6 reports NWA and LWA observations.",
            target_fields=["Cs", "D"],
        )
        self.assertIn("EXECUTABLE SCOPE CONTRACT (APPLY BEFORE COUNTING)", prompt)
        self.assertIn("eligible_unique_complete", prompt)
        self.assertIn("aggregate_class allows only normal_weight", prompt)

        payload = {
            "status": "accepted",
            "candidates": [{"id": "A", "count": 34, "logic": "all Table 6 rows"}],
            "pick": {"winner_id": "A", "reasoning": "Table 6 has 34 rows"},
        }

        def fake_llm(**kwargs):
            return {"choices": [{"message": {"content": json.dumps(payload)}}]}

        result = run_row_counting_phase(
            pdf_text="Table 6 reports NWA and LWA observations.",
            instructions=instructions,
            llm_call_fn=fake_llm,
            config=RowCountingConfig(manifest_enabled=False),
            target_fields=["Cs", "D"],
        )
        self.assertEqual(result.status, "failed")
        self.assertEqual(result.winner_count, 0)
        self.assertIn("missing controls object", result.all_candidates["A"].error)

    def test_scoped_inline_contract_requires_scope_on_every_observation(self):
        prompt = build_row_counting_prompt(
            (
                "EXTRACTION_MODE: evidence_routed\n"
                "SCOPE_CONTRACT_JSON={\"aggregate_class\":{\"allowed\":[\"normal_weight\"]},"
                "\"binder_constituents\":{\"allowed_subset\":[\"portland_cement\"]}}"
            ),
            "Table 6 reports one NWA observation.",
            inline_manifest=True,
        )
        self.assertIn("scope object containing EVERY field", prompt)
        self.assertIn('"scope": {"scope field": "source-supported contract value"}', prompt)

    def test_scoped_manifest_excludes_reproduced_and_target_incomplete_objects(self):
        instructions = (
            "SCOPE_CONTRACT_JSON={"
            "\"aggregate_class\":{\"allowed\":[\"normal_weight\"]},"
            "\"source_provenance\":{\"allowed\":[\"current_study\"]}}"
        )
        payload = {
            "status": "accepted",
            "row_definition": "one in-scope current-study profile",
            "observations": [
                {
                    "id": "current",
                    "descriptor": "NWA current-study profile",
                    "dimensions": {"mixture": "NWA", "age": "5 years"},
                    "scope": {"aggregate_class": "normal_weight", "source_provenance": "current_study"},
                    "evidence": {"kind": "table", "label": "Table 6", "locator": "Table 6 NWA 5 years"},
                    "target_availability": {"Cs": "reported", "D": "reported"},
                },
                {
                    "id": "prior",
                    "descriptor": "NWA profile from previous study",
                    "dimensions": {"mixture": "NWA", "age": "3 years"},
                    "scope": {"aggregate_class": "normal_weight", "source_provenance": "secondary_or_reproduced"},
                    "evidence": {"kind": "figure", "label": "Figure 2", "locator": "Figure 2 NWA 3 years"},
                    "target_availability": {"Cs": "figure_only", "D": "figure_only"},
                },
                {
                    "id": "missing-d",
                    "descriptor": "NWA profile lacking D",
                    "dimensions": {"mixture": "NWA", "age": "1 year"},
                    "scope": {"aggregate_class": "normal_weight", "source_provenance": "current_study"},
                    "evidence": {"kind": "figure", "label": "Figure 3", "locator": "Figure 3 NWA 1 year"},
                    "target_availability": {"Cs": "figure_only", "D": "missing"},
                },
            ],
        }
        manifest = parse_observation_manifest(
            json.dumps(payload),
            expected_count=1,
            source_text="Table 6 NWA 5 years. Figure 2 NWA 3 years. Figure 3 NWA 1 year.",
            require_verified_evidence=True,
            target_fields=["Cs", "D"],
            extraction_mode="evidence_routed",
            reconstruction_method="fick_1d_erfc",
            scope_contract=resolve_scope_contract(instructions),
        )
        self.assertTrue(manifest.complete)
        self.assertEqual(manifest.manifest_count, 1)
        self.assertEqual(manifest.scope_excluded_count, 1)
        self.assertEqual(manifest.target_excluded_count, 1)
        self.assertEqual(len(manifest.excluded_observations), 2)
        self.assertTrue(any(issue.startswith("TARGET_UNAVAILABLE_OBSERVATION_EXCLUDED:") for issue in manifest.issues))

    def test_source34_scoped_table_universe_is_eight_rows(self):
        scope_json = (
            '{"material_class":{"allowed":["concrete"]},'
            '"exposure_type":{"allowed":["natural_marine"]},'
            '"aggregate_class":{"allowed":["normal_weight"]},'
            '"surface_treatment":{"allowed":["untreated"]},'
            '"binder_constituents":{"allowed_subset":["portland_cement","fly_ash","ggbfs"]},'
            '"nominal_exposure_years":{"min":1},'
            '"source_provenance":{"allowed":["current_study"]}}'
        )
        instructions = (
            "EXTRACTION_MODE: evidence_routed\n"
            "RECONSTRUCTION_METHOD: fick_1d_erfc\n"
            f"SCOPE_CONTRACT_JSON={scope_json}"
        )
        rows = [
            ("0.35 CEM I NWA XS2", ["portland_cement"]),
            ("0.35 CEM I NWA XS3", ["portland_cement"]),
            ("0.45 CEM I NWA XS2", ["portland_cement"]),
            ("0.45 CEM I NWA XS3", ["portland_cement"]),
            ("0.45 CEM II/A-V NWA XS3", ["portland_cement", "fly_ash"]),
            ("0.45 CEM II/B-V NWA XS3", ["portland_cement", "fly_ash"]),
            ("0.55 CEM I NWA XS2", ["portland_cement"]),
            ("0.55 CEM I NWA XS3", ["portland_cement"]),
        ]
        source = "Table 6\n" + "\n".join(
            f"{label} 5 years D Cs" for label, _ in rows
        )
        observations = []
        for index, (label, binders) in enumerate(rows, 1):
            parts = label.split()
            observations.append({
                "id": f"table6-{index}",
                "descriptor": f"{label} at 5 years",
                "dimensions": {
                    "mixture_id": " ".join(parts[:-1]),
                    "exposure_zone": parts[-1],
                    "duration_id": "5 years",
                    "profile_id": f"{label} 5 years",
                },
                "scope": {
                    "material_class": "concrete",
                    "exposure_type": "natural_marine",
                    "aggregate_class": "normal_weight",
                    "surface_treatment": "untreated",
                    "binder_constituents": binders,
                    "nominal_exposure_years": 5,
                    "source_provenance": "current_study",
                },
                "evidence": {
                    "kind": "table",
                    "label": "Table 6",
                    "locator": f"Table 6 {label} 5 years",
                },
                "target_availability": {"Cs": "reported", "D": "reported"},
            })
        payload = {
            "status": "accepted",
            "candidates": [{
                "id": "A",
                "count": 8,
                "logic": "one current-study, in-scope Table 6 NWA pair per mixture and zone",
                "controls": {
                    "scope_applied": True,
                    "target_completeness_applied": True,
                    "identity_deduplication_applied": True,
                },
                "accounting": {
                    "eligible_unique_complete": 8,
                    "scope_excluded": 26,
                    "target_incomplete": 0,
                    "identity_duplicates": 0,
                },
            }],
            "pick": {"winner_id": "A", "reasoning": "Table 6 has eight scoped pairs"},
            "row_definition": "one current-study, in-scope Table 6 NWA pair",
            "has_more": False,
            "observations": observations,
        }

        def fake_llm(**kwargs):
            return {
                "choices": [{"message": {"content": json.dumps(payload)}}],
                "_finish_reason": "stop",
            }

        result = run_row_counting_phase(
            pdf_text=source,
            instructions=instructions,
            llm_call_fn=fake_llm,
            config=RowCountingConfig(
                manifest_enabled=True,
                manifest_retries=0,
                inline_manifest=True,
                inline_manifest_limit=30,
            ),
            target_fields=["Cs", "D"],
        )
        self.assertEqual(result.status, "accepted")
        self.assertEqual(result.winner_count, 8)
        self.assertEqual(result.manifest_generation_mode, "counter_inline")
        self.assertEqual(result.manifest_count, 8)
        self.assertEqual(result.manifest_status, "accepted")

    def test_source34_table_and_figure_aliases_collapse_to_eight_identities(self):
        table_rows = [
            ("CEM I, NWA, w/b 0.35", "XS2", ["portland_cement"]),
            ("CEM I, NWA, w/b 0.35", "XS3", ["portland_cement"]),
            ("CEM I, NWA, w/b 0.45", "XS2", ["portland_cement"]),
            ("CEM I, NWA, w/b 0.45", "XS3", ["portland_cement"]),
            ("CEM II/A-V, NWA, w/b 0.45", "XS3", ["portland_cement", "fly_ash"]),
            ("CEM II/B-V, NWA, w/b 0.45", "XS3", ["portland_cement", "fly_ash"]),
            ("CEM I, NWA, w/b 0.55", "XS2", ["portland_cement"]),
            ("CEM I, NWA, w/b 0.55", "XS3", ["portland_cement"]),
        ]
        observations = []
        for index, (mixture, zone, binders) in enumerate(table_rows, 1):
            observations.append({
                "id": f"table-{index}",
                "descriptor": f"{mixture}, {zone}, 5 years",
                "dimensions": {
                    "mixture_id": mixture,
                    "exposure_zone": zone,
                    "duration_id": "5 years",
                    "profile_id": f"{mixture}, {zone}, 5 years",
                },
                "scope": {"binder_constituents": binders},
                "evidence": {"kind": "table", "label": "Table 6", "locator": f"Table 6 {index}"},
                "target_availability": {"Cs": "reported", "D": "reported"},
            })
        for binder_label in ("CEM_I", "CEM_II_A_V", "CEM_II_B_V"):
            mixture = binder_label.replace("_", " ").replace("CEM II A V", "CEM II/A-V").replace("CEM II B V", "CEM II/B-V")
            observations.append({
                "id": f"NWAC-{binder_label}-XS3-5y",
                "descriptor": f"NWAC with {mixture}, w/b 0.45, XS3, 5 years",
                "dimensions": {
                    "mixture_id": f"NWAC, w/b 0.45, {mixture}",
                    "exposure_zone": "XS3",
                    "duration_id": "5 years",
                    "profile_id": f"NWAC-{binder_label}-XS3-5y",
                },
                "scope": {
                    "binder_constituents": (
                        ["portland_cement"]
                        if binder_label == "CEM_I"
                        else ["portland_cement", "fly_ash"]
                    )
                },
                "evidence": {"kind": "figure", "label": "Fig. 22", "locator": binder_label},
                "target_availability": {"Cs": "table_reported", "D": "figure_only"},
            })
        manifest = parse_observation_manifest(
            json.dumps({
                "status": "accepted",
                "row_definition": "one mixture, zone and duration identity",
                "observations": observations,
            }),
            expected_count=8,
            target_fields=["Cs", "D"],
            extraction_mode="evidence_routed",
            reconstruction_method="fick_1d_erfc",
        )
        self.assertTrue(manifest.complete)
        self.assertEqual(manifest.manifest_count, 8)
        self.assertEqual(manifest.identity_aliases_collapsed, 3)
        self.assertFalse(any(issue.startswith("FIGURE_VALUE_RECOVERY_REQUIRED:") for issue in manifest.issues))

    def test_source_locator_numbers_do_not_split_scientific_identity(self):
        common = {
            "mixture_id": "CEM II/B-V, NWA, w/b 0.45",
            "exposure_zone": "XS3",
            "duration_id": "5 years",
        }
        observations = [
            {
                "id": "table-route",
                "descriptor": "CEM II/B-V NWA, XS3, 5 years",
                "dimensions": {
                    **common,
                    "profile_id": "CEM II/B-V NWA w/b 0.45 XS3 5 years Table 6",
                },
                "evidence": {"kind": "table", "label": "Table 6", "locator": "Table 6 CEM II/B-V NWA"},
                "target_availability": {"Cs": "reported", "D": "reported"},
            },
            {
                "id": "figure-route",
                "descriptor": "CEM II/B-V NWA, XS3, 5 years",
                "dimensions": {
                    **common,
                    "profile_id": "CEM II/B-V NWA w/b 0.45 XS3 5 years Fig. 22",
                },
                "evidence": {"kind": "figure", "label": "Fig. 22", "locator": "CEM II/B-V NWA"},
                "target_availability": {"Cs": "reported", "D": "figure_only"},
            },
        ]
        manifest = parse_observation_manifest(
            json.dumps({
                "status": "accepted",
                "row_definition": "one mixture, zone and duration identity",
                "observations": observations,
            }),
            expected_count=1,
            target_fields=["Cs", "D"],
            extraction_mode="evidence_routed",
            reconstruction_method="fick_1d_erfc",
        )
        self.assertTrue(manifest.complete)
        self.assertEqual(manifest.manifest_count, 1)
        self.assertEqual(manifest.identity_aliases_collapsed, 1)

    def test_panel_identity_survives_source_locator_normalization(self):
        observations = []
        for panel in ("A", "B"):
            observations.append({
                "id": f"panel-{panel}",
                "descriptor": f"M1 panel {panel}",
                "dimensions": {
                    "mixture_id": "M1",
                    "exposure_zone": "XS3",
                    "duration_id": "5 years",
                    "profile_id": f"Figure 8 panel {panel} specimen S1",
                },
                "evidence": {"kind": "figure", "label": "Figure 8", "locator": f"panel {panel} specimen S1"},
                "target_availability": {"Cs": "figure_only", "D": "derived"},
            })
        manifest = parse_observation_manifest(
            json.dumps({
                "status": "accepted",
                "row_definition": "one panel-specific profile",
                "observations": observations,
            }),
            expected_count=2,
            target_fields=["Cs", "D"],
            extraction_mode="evidence_routed",
            reconstruction_method="fick_1d_erfc",
        )
        self.assertEqual(manifest.manifest_count, 2)
        self.assertEqual(manifest.identity_aliases_collapsed, 0)

    def test_profile_residual_preserves_distinct_specimens(self):
        observations = []
        for specimen in ("A", "B"):
            observations.append({
                "id": f"specimen-{specimen}",
                "descriptor": f"M1 specimen {specimen}",
                "dimensions": {
                    "mixture_id": "CEM I, NWA, w/b 0.45",
                    "exposure_zone": "XS3",
                    "duration_id": "5 years",
                    "profile_id": f"specimen {specimen}",
                },
                "evidence": {"kind": "table", "label": "Table 1", "locator": f"specimen {specimen}"},
                "target_availability": {"Cs": "reported", "D": "reported"},
            })
        manifest = parse_observation_manifest(
            json.dumps({
                "status": "accepted",
                "row_definition": "one specimen profile",
                "observations": observations,
            }),
            expected_count=2,
            target_fields=["Cs", "D"],
        )
        self.assertTrue(manifest.complete)
        self.assertEqual(manifest.manifest_count, 2)
        self.assertEqual(manifest.identity_aliases_collapsed, 0)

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

    def test_all_extraction_prompts_enforce_literal_source_precedence(self):
        schema = {"fields": [{"name": "w_b", "type": "number"}]}
        regular = synthesize_extraction_prompt(
            schema, "Extract the reported values.", "Table 1 water/binder ratio 0.66"
        )
        constrained = synthesize_constrained_extraction_prompt(
            schema,
            "Extract the reported values.",
            "Table 1 water/binder ratio 0.66",
            row_count=1,
            row_descriptions=None,
        )
        for prompt in (regular, constrained):
            self.assertIn("SOURCE-VALUE PRECEDENCE", prompt)
            self.assertIn("explicit field value has higher precedence", prompt)
            self.assertIn("Do not recompute or replace a reported ratio", prompt)

    def test_source_reported_counter_accepts_verified_inline_manifest_in_one_call(self):
        calls = []
        response_payload = {
            "status": "accepted",
            "candidates": [{
                "id": "A",
                "count": 1,
                "logic": "one mixture x age with reported Cs and D",
            }],
            "pick": {"winner_id": "A", "reasoning": "matches the rules"},
            "row_definition": "one mixture x age with reported Cs and D",
            "has_more": False,
            "observations": [{
                "id": "PC-1y",
                "descriptor": "PC at one year",
                "dimensions": {"mixture": "PC", "age": "1 year"},
                "evidence": [{
                    "kind": "table",
                    "label": "Table 1",
                    "locator": "Table 1 row PC at 1 year",
                }],
                "target_availability": {"Cs": "reported", "D": "reported"},
            }],
        }

        def fake_llm(**kwargs):
            calls.append(kwargs)
            return {
                "choices": [{"message": {"content": json.dumps(response_payload)}}],
                "_finish_reason": "stop",
            }

        result = run_row_counting_phase(
            pdf_text="Table 1 row PC at 1 year reports Cs and D.",
            instructions="EXTRACTION_MODE: source_reported",
            llm_call_fn=fake_llm,
            config=RowCountingConfig(
                manifest_enabled=True,
                manifest_retries=1,
                inline_manifest=True,
                inline_manifest_limit=30,
            ),
            schema_fields=["mixture", "age", "Cs", "D"],
            target_fields=["Cs", "D"],
        )
        self.assertEqual(len(calls), 1)
        self.assertEqual(result.manifest_generation_mode, "counter_inline")
        self.assertEqual(result.manifest_status, "accepted")
        self.assertEqual(result.manifest_count, 1)
        self.assertIn("SOURCE-REPORTED FAST PATH", calls[0]["user_prompt"])

    def test_study11_table_continuations_use_one_inline_manifest_call(self):
        groups = ("PC Control", "P/PFA", "P/GBS")
        ages = ("6 months", "1 year", "2 years", "3 years", "6 years", "8 years")
        target_pairs = {
            "PC Control": (("9.5", "0.35"), ("3.0", "0.69"), ("7.6", "0.38"),
                           ("5.6", "0.42"), ("10", "0.28"), ("8.7", "0.31")),
            "P/PFA": (("4.3", "0.42"), ("2.0", "0.53"), ("1.9", "0.45"),
                      ("1.1", "0.54"), ("0.81", "0.48"), ("0.59", "0.56")),
            "P/GBS": (("7.5", "0.58"), ("2.9", "0.68"), ("1.9", "0.46"),
                      ("0.99", "0.54"), ("1.0", "0.46"), ("0.63", "0.48")),
        }
        source_lines = [
            "Table 4",
            "Best-fit diffusion coefficients and surface concentrations",
            "| Concrete mix | Age | Da x 10^-12 m2/s | Cs percent concrete |",
        ]
        observations = []
        for group in groups:
            for index, age in enumerate(ages):
                printed_group = group if index == 0 else ""
                d_value, cs_value = target_pairs[group][index]
                source_lines.append(
                    f"| {printed_group} | {age} | {d_value} | {cs_value} |"
                )
                observations.append({
                    "id": f"{group}-{age}",
                    "descriptor": f"{group} at {age}",
                    "dimensions": {"mixture": group, "age": age},
                    "evidence": [{
                        "kind": "table",
                        "label": "Table 4",
                        "locator": f"Table 4, row {group}, age {age}",
                    }],
                    "target_availability": {"Cs": "reported", "D": "reported"},
                })
        payload = {
            "status": "accepted",
            "candidates": [{
                "id": "A",
                "count": 18,
                "logic": "one concrete mixture x exposure age with reported Cs and D",
            }],
            "pick": {"winner_id": "A", "reasoning": "Table 4 reports 18 pairs"},
            "row_definition": "one concrete mixture x exposure age with reported Cs and D",
            "has_more": False,
            "observations": observations,
        }
        calls = []

        def fake_llm(**kwargs):
            calls.append(kwargs)
            return {
                "choices": [{"message": {"content": json.dumps(payload)}}],
                "_finish_reason": "stop",
            }

        result = run_row_counting_phase(
            pdf_text="\n".join(source_lines),
            instructions="EXTRACTION_MODE: source_reported",
            llm_call_fn=fake_llm,
            config=RowCountingConfig(
                manifest_enabled=True,
                manifest_retries=1,
                inline_manifest=True,
                inline_manifest_limit=30,
            ),
            schema_fields=["mixture", "age", "Cs", "D"],
            target_fields=["Cs", "D"],
        )
        self.assertEqual(len(calls), 1)
        self.assertEqual(result.manifest_generation_mode, "counter_inline")
        self.assertEqual(result.manifest_status, "accepted")
        self.assertEqual(result.manifest_grounded_count, 18)
        self.assertEqual(result.manifest_issues, [])

    def test_table_locator_rejects_age_absent_from_anchored_table(self):
        payload = {
            "status": "accepted",
            "row_definition": "one mixture x age",
            "has_more": False,
            "observations": [{
                "descriptor": "P/PFA at 4 years",
                "dimensions": {"mixture": "P/PFA", "age": "4 years"},
                "evidence": [{
                    "kind": "table",
                    "label": "Table 4",
                    "locator": "Table 4, row P/PFA, age 4 years",
                }],
                "target_availability": {"Cs": "reported", "D": "reported"},
            }],
        }
        manifest = parse_observation_manifest(
            json.dumps(payload),
            expected_count=1,
            source_text=(
                "Table 4\n| Concrete mix | Age | D | Cs |\n"
                "| P/PFA | 1 year | 2.0 | 0.53 |\nTable 5\n| 4 years |"
            ),
            require_verified_evidence=True,
            target_fields=["Cs", "D"],
            extraction_mode="source_reported",
        )
        self.assertEqual(manifest.status, "partial")
        self.assertEqual(manifest.grounded_count, 0)
        self.assertTrue(any(issue.startswith("UNVERIFIED_EVIDENCE:") for issue in manifest.issues))

    def test_manifest_evidence_failure_is_not_a_row_count_mismatch(self):
        self.assertEqual(
            manifest_incomplete_quality_flag(18, 18),
            "OBSERVATION_MANIFEST_EVIDENCE_INCOMPLETE",
        )
        self.assertEqual(
            manifest_incomplete_quality_flag(17, 18),
            "OBSERVATION_MANIFEST_COUNT_MISMATCH",
        )

    def test_profile_counter_never_receives_source_reported_fast_path_by_default(self):
        prompt = build_row_counting_prompt(
            "EXTRACTION_MODE: profile_reconstruction\n"
            "RECONSTRUCTION_METHOD: fick_1d_erfc",
            "Figure 1 reports profiles.",
            inline_manifest=False,
        )
        self.assertNotIn("SOURCE-REPORTED FAST PATH", prompt)
        self.assertNotIn('"observations"', prompt)

    def test_source_reported_prompt_prohibits_synthetic_row_ordinals(self):
        prompt = build_row_counting_prompt(
            "EXTRACTION_MODE: source_reported",
            "Table 4 reports one row.",
            inline_manifest=True,
        )
        self.assertIn("Never invent ordinal row numbers", prompt)
        self.assertIn("actual printed row content", prompt)

    def test_invalid_inline_manifest_falls_back_to_existing_manifest_call(self):
        calls = []
        counter_payload = {
            "status": "accepted",
            "candidates": [{
                "id": "A", "count": 1, "logic": "one mixture x age",
            }],
            "pick": {"winner_id": "A", "reasoning": "matches"},
            "row_definition": "one mixture x age",
            "has_more": False,
            "observations": [{
                "descriptor": "PC at one year",
                "dimensions": {"mixture": "PC", "age": "1 year"},
                "evidence": [{"kind": "table", "locator": "row never"}],
                "target_availability": {"Cs": "reported", "D": "reported"},
            }],
        }
        manifest_payload = {
            "status": "accepted",
            "has_more": False,
            "row_definition": "one mixture x age",
            "observations": [{
                "descriptor": "PC at one year",
                "dimensions": {"mixture": "PC", "age": "1 year"},
                "evidence": [{
                    "kind": "table",
                    "label": "Table 1",
                    "locator": "Table 1 row PC at 1 year",
                }],
                "target_availability": {"Cs": "reported", "D": "reported"},
            }],
        }

        def fake_llm(**kwargs):
            calls.append(kwargs)
            payload = counter_payload if len(calls) == 1 else manifest_payload
            return {
                "choices": [{"message": {"content": json.dumps(payload)}}],
                "_finish_reason": "stop",
            }

        result = run_row_counting_phase(
            pdf_text="Table 1 row PC at 1 year reports Cs and D.",
            instructions="EXTRACTION_MODE: source_reported",
            llm_call_fn=fake_llm,
            config=RowCountingConfig(
                manifest_enabled=True,
                manifest_retries=0,
                inline_manifest=True,
                inline_manifest_limit=30,
            ),
            target_fields=["Cs", "D"],
        )
        self.assertEqual(len(calls), 2)
        self.assertEqual(result.manifest_generation_mode, "separate_manifest")
        self.assertEqual(result.manifest_status, "accepted")

    def test_evidence_routed_mode_resolves_and_accepts_mixed_route_manifest(self):
        instructions = (
            "EXTRACTION_MODE: evidence_routed\n"
            "RECONSTRUCTION_METHOD: fick_1d_erfc; c0=0; convection_zone_mm=0; "
            "weighting=uniform; min_points=4; min_r2=0.90\n"
        )
        self.assertEqual(resolve_extraction_mode(instructions)["mode"], "evidence_routed")
        response = json.dumps({
            "status": "accepted",
            "row_definition": "one marine profile x age",
            "observations": [
                {
                    "descriptor": "M1 tabulated pair",
                    "dimensions": {"mix": "M1", "age": "1 year"},
                    "evidence": {"kind": "table", "label": "Table 2", "locator": "Table 2 row M1 age 1 year"},
                    "target_availability": {"Cs": "reported", "D": "reported"},
                },
                {
                    "descriptor": "M2 plotted profile",
                    "dimensions": {"mix": "M2", "age": "2 years"},
                    "evidence": {"kind": "figure", "label": "Figure 3", "locator": "Figure 3 M2 age 2 years"},
                    "target_availability": {"Cs": "figure_only", "D": "derived"},
                },
            ],
        })
        manifest = parse_observation_manifest(
            response,
            expected_count=2,
            source_text="Table 2 row M1 age 1 year. Figure 3 M2 age 2 years.",
            require_verified_evidence=True,
            target_fields=["Cs", "D"],
            extraction_mode="evidence_routed",
            reconstruction_method=resolve_extraction_mode(instructions)["reconstruction_method"],
        )
        self.assertFalse(any(issue.startswith("DERIVED_TARGET_NOT_ALLOWED:") for issue in manifest.issues))
        self.assertEqual(
            sum(issue.startswith("FIGURE_VALUE_RECOVERY_REQUIRED:") for issue in manifest.issues),
            1,
        )

        class CountResult:
            winner_count = 2
            row_descriptions = [item.to_dict() for item in manifest.observations]
            manifest_count = 2
            manifest_grounded_count = 2
            manifest_coverage_complete = True
            manifest_source_chars = 60
            manifest_chars_analyzed = 60
            manifest_response_truncated = False
            manifest_status = manifest.status
            manifest_issues = manifest.issues

        plan = resolve_observation_plan(CountResult(), allow_figure_recovery=True)
        self.assertTrue(plan["manifest_ready"])
        self.assertEqual(len(plan["controlled_specs"]), 2)

    def test_evidence_routed_counter_and_manifest_expose_all_routes(self):
        instructions = (
            "EXTRACTION_MODE: evidence_routed\n"
            "RECONSTRUCTION_METHOD: fick_1d_erfc; c0=0; convection_zone_mm=0; "
            "weighting=uniform; min_points=4; min_r2=0.90"
        )
        counter = build_row_counting_prompt(
            instructions,
            "Table 1, Figure 2, and chloride profiles.",
            target_fields=["Cs", "D"],
            inline_manifest=True,
        )
        self.assertIn("EVIDENCE-ROUTED MODE", counter)
        self.assertIn("EVIDENCE-ROUTED FAST PATH", counter)
        self.assertIn("reported|figure_only|derived|missing|uncertain", counter)
        manifest = build_observation_manifest_prompt(
            instructions=instructions,
            pdf_text="Table 1, Figure 2, and chloride profiles.",
            expected_count=3,
            row_definition="one profile x age",
            target_fields=["Cs", "D"],
        )
        self.assertIn("supplied supplementary data", manifest)
        self.assertIn("Mixed routes within one observation", manifest)
        self.assertIn("profile_reconstruction or evidence_routed mode", manifest)

    def test_manifest_preserves_counter_source_universe_rationale(self):
        prompt = build_observation_manifest_prompt(
            instructions="EXTRACTION_MODE: evidence_routed",
            pdf_text="Figures 7 and 12 repeat the same 10-year profiles.",
            expected_count=72,
            row_definition="one mixture x zone x age",
            row_count_reasoning="Six mixes, two zones, six unique ages; Figure 12 repeats Figure 7.",
        )
        self.assertIn("COUNTER'S SOURCE-DERIVED UNIVERSE RATIONALE", prompt)
        self.assertIn("Six mixes, two zones, six unique ages", prompt)
        self.assertIn("corroborating evidence for one observation", prompt)

    def test_evidence_routed_inline_manifest_completes_in_one_call(self):
        calls = []
        payload = {
            "status": "accepted",
            "candidates": [{"id": "A", "count": 1, "logic": "one profile x age"}],
            "pick": {"winner_id": "A", "reasoning": "matches"},
            "row_definition": "one profile x age",
            "has_more": False,
            "observations": [{
                "descriptor": "M1 at one year",
                "dimensions": {"mix": "M1", "age": "1 year"},
                "evidence": [{"kind": "figure", "label": "Figure 2", "locator": "Figure 2 M1 age 1 year"}],
                "target_availability": {"Cs": "derived", "D": "derived"},
            }],
        }

        def fake_llm(**kwargs):
            calls.append(kwargs)
            return {"choices": [{"message": {"content": json.dumps(payload)}}], "_finish_reason": "stop"}

        result = run_row_counting_phase(
            pdf_text="Figure 2 M1 age 1 year shows the experimental profile.",
            instructions=(
                "EXTRACTION_MODE: evidence_routed\n"
                "RECONSTRUCTION_METHOD: fick_1d_erfc; c0=0; convection_zone_mm=0; "
                "weighting=uniform; min_points=4; min_r2=0.90"
            ),
            llm_call_fn=fake_llm,
            config=RowCountingConfig(
                manifest_enabled=True,
                manifest_retries=0,
                inline_manifest=True,
                inline_manifest_limit=30,
            ),
            target_fields=["Cs", "D"],
        )
        self.assertEqual(len(calls), 1)
        self.assertEqual(result.manifest_generation_mode, "counter_inline")
        self.assertEqual(result.manifest_status, "accepted")

    def test_continuation_locator_is_grounded_by_table_group_and_age(self):
        response = json.dumps({
            "status": "accepted",
            "row_definition": "one mixture x age",
            "observations": [{
                "descriptor": "PC Control at one year",
                "dimensions": {"mix": "PC Control", "age": "1 year"},
                "evidence": [{
                    "kind": "table",
                    "label": "Table 4",
                    "locator": "Table 4, continuation row, age 1 year (under PC Control)",
                }],
                "target_availability": {"Cs": "reported", "D": "reported"},
            }],
        })
        source = (
            "Table 4 Best fit values PC Control 6 months 9.5 0.35 "
            "1 year 3.0 0.69 2 years 7.6 0.38"
        )
        manifest = parse_observation_manifest(
            response,
            expected_count=1,
            source_text=source,
            require_verified_evidence=True,
            target_fields=["Cs", "D"],
            extraction_mode="source_reported",
        )
        self.assertTrue(manifest.complete)
        self.assertEqual(manifest.grounded_count, 1)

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

    def test_evidence_routed_mode_authorizes_declared_reconstruction(self):
        resolved = resolve_extraction_mode(
            "EXTRACTION_MODE: evidence_routed\n"
            "RECONSTRUCTION_METHOD: fick_1d_erfc; min_points=4"
        )
        self.assertEqual(resolved["mode"], "evidence_routed")
        self.assertTrue(
            reconstruction_is_authorized(
                resolved["mode"], resolved["reconstruction_method"]
            )
        )

    def test_integrity_controls_require_explicit_directives(self):
        self.assertEqual(
            parse_integrity_policy("Remove duplicates in the final discussion."),
            {"remove_exact_duplicates": False, "require_complete_targets": False},
        )
        self.assertEqual(
            parse_integrity_policy(
                "DUPLICATE_POLICY=remove_canonical_exact_duplicates\n"
                "VALIDATED_TARGET_POLICY=require_complete_targets"
            ),
            {"remove_exact_duplicates": True, "require_complete_targets": True},
        )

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
