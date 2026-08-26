import math
import unittest

import numpy as np
from scipy.special import erfc

from profile_reconstruction import (
    calibrated_profile_points,
    fit_fick_profile,
    fit_fick_profile_fixed_cs,
    fit_digitization_sensitivity,
    parse_reconstruction_method,
    reconstruct_profile_targets,
)


METHOD = "fick_1d_erfc; c0=0; convection_zone_mm=0; weighting=uniform; min_points=4; min_r2=0.90"
CALIBRATED_METHOD = METHOD + "; digitization=calibrated_coordinates; coordinate_uncertainty=2; max_d_relative_span=0.50"


class ProfileReconstructionTests(unittest.TestCase):
    def test_fixed_reported_cs_recovers_d_without_overwriting_cs(self):
        cs, d, age = 0.62, 2.4e-12, 5.0
        depth = np.array([0, 5, 10, 15, 20, 30], dtype=float)
        chloride = cs * erfc((depth / 1000) / (2 * np.sqrt(d * age * 365 * 24 * 3600)))
        fit = fit_fick_profile_fixed_cs(
            depth, chloride, age, fixed_cs=cs, c0=0, convection_zone_mm=0, min_points=4,
        )
        self.assertTrue(math.isclose(fit["cs"], cs, rel_tol=1e-12))
        self.assertTrue(math.isclose(fit["d"], d, rel_tol=1e-5))
        self.assertEqual(fit["fit_strategy"], "conditional_d_fixed_reported_cs")

    def test_calibrated_coordinates_convert_to_physical_values(self):
        profile = {
            "axis_calibration": {
                "plot_bounds": {"left": 100, "right": 600, "top": 200, "bottom": 700},
                "x_axis": {"min": 0, "max": 5, "scale": "linear", "to_mm": 10},
                "y_axis": {"min": 0, "max": 1, "scale": "linear"},
            },
            "coordinate_points": [
                {"u": 100, "v": 200},
                {"u": 350, "v": 450},
                {"u": 600, "v": 700},
            ],
        }
        depths, chlorides = calibrated_profile_points(profile)
        self.assertEqual(depths, [0.0, 25.0, 50.0])
        self.assertEqual(chlorides, [1.0, 0.5, 0.0])

    def test_calibrated_reconstruction_records_digitization_sensitivity(self):
        config = parse_reconstruction_method(CALIBRATED_METHOD)
        cs, d, age = 0.8, 2e-12, 5.0
        depths = np.array([0, 5, 10, 15, 20, 30], dtype=float)
        chlorides = cs * erfc((depths / 1000) / (2 * np.sqrt(d * age * 365 * 24 * 3600)))
        profile = {
            "axis_calibration": {
                "plot_bounds": {"left": 100, "right": 600, "top": 200, "bottom": 700},
                "x_axis": {"min": 0, "max": 50, "scale": "linear", "to_mm": 1},
                "y_axis": {"min": 0, "max": 1, "scale": "linear"},
            },
            "coordinate_points": [
                {"u": 100 + depth / 50 * 500, "v": 200 + (1 - chloride) * 500}
                for depth, chloride in zip(depths, chlorides)
            ],
        }
        fit = fit_digitization_sensitivity(profile, age, config)
        self.assertGreater(fit["r2"], 0.999)
        self.assertIn("d_relative_span", fit["digitization_sensitivity"])
        self.assertEqual(fit["digitization_sensitivity"]["successful_perturbations"], 7)

    def test_calibrated_mode_records_converted_point_audit(self):
        rows = [{"Cs": None, "D": None, "__observation_id": "obs1"}]
        observations = [{"id": "obs1", "target_availability": {"Cs": "derived", "D": "derived"}}]
        cs, d, age = 0.8, 2e-12, 5.0
        depths = np.array([0, 5, 10, 15, 20, 30], dtype=float)
        chlorides = cs * erfc((depths / 1000) / (2 * np.sqrt(d * age * 365 * 24 * 3600)))
        profile = {
            "observation_id": "obs1",
            "age_years": age,
            "status": "digitized",
            "axis_calibration": {
                "plot_bounds": {"left": 100, "right": 600, "top": 200, "bottom": 700},
                "x_axis": {"min": 0, "max": 50, "scale": "linear", "to_mm": 1},
                "y_axis": {"min": 0, "max": 1, "scale": "linear"},
            },
            "coordinate_points": [
                {"u": 100 + depth / 50 * 500, "v": 200 + (1 - chloride) * 500}
                for depth, chloride in zip(depths, chlorides)
            ],
        }

        def fake_call(**kwargs):
            import json
            return {"choices": [{"message": {"content": json.dumps({"profiles": [profile]})}}]}

        result, audit = reconstruct_profile_targets(
            "x.pdf", rows, observations, ["Cs", "D"], CALIBRATED_METHOD, fake_call,
        )
        self.assertEqual(audit["successful_profiles"], 1)
        point_audit = result[0]["__profile_reconstruction"]["calibrated_points"]
        self.assertEqual(len(point_audit), 6)
        self.assertTrue(all("retained_for_fit" in point for point in point_audit))

    def test_calibrated_mode_prefers_same_profile_reported_cs(self):
        rows = [{"Cs": 0.62, "D": None, "__observation_id": "obs1"}]
        observations = [{"id": "obs1", "target_availability": {"Cs": "reported", "D": "derived"}}]
        d, age = 2.4e-12, 5.0
        depths = np.array([0, 5, 10, 15, 20, 30], dtype=float)
        chlorides = 0.62 * erfc((depths / 1000) / (2 * np.sqrt(d * age * 365 * 24 * 3600)))
        profile = {
            "observation_id": "obs1", "age_years": age, "status": "digitized",
            "calibrated_segments": [{
                "axis_calibration": {
                    "plot_bounds": {"left": 100, "right": 600, "top": 200, "bottom": 700},
                    "x_axis": {"min": 0, "max": 50, "scale": "linear", "to_mm": 1},
                    "y_axis": {"min": 0, "max": 1, "scale": "linear"},
                },
                "coordinate_points": [
                    {"u": 100 + depth / 50 * 500, "v": 200 + (1 - chloride) * 500}
                    for depth, chloride in zip(depths, chlorides)
                ],
            }],
        }

        def fake_call(**kwargs):
            import json
            return {"choices": [{"message": {"content": json.dumps({"profiles": [profile]})}}]}

        result, audit = reconstruct_profile_targets(
            "x.pdf", rows, observations, ["Cs", "D"], CALIBRATED_METHOD, fake_call,
        )
        self.assertEqual(result[0]["Cs"], 0.62)
        self.assertEqual(audit["successful_profiles"], 1)
        self.assertEqual(
            result[0]["__profile_reconstruction"]["fit_strategy"],
            "conditional_d_fixed_reported_cs",
        )

    def test_requires_all_method_assumptions(self):
        with self.assertRaises(ValueError):
            parse_reconstruction_method("fick_1d_erfc")

    def test_recovers_known_fick_parameters(self):
        cs, d, age = 0.83, 1.8e-12, 5.0
        depth = np.array([0, 5, 10, 15, 20, 30], dtype=float)
        chloride = cs * erfc((depth / 1000) / (2 * np.sqrt(d * age * 365 * 24 * 3600)))
        fit = fit_fick_profile(depth, chloride, age, c0=0, convection_zone_mm=0, min_points=4)
        self.assertTrue(math.isclose(fit["cs"], cs, rel_tol=1e-5))
        self.assertTrue(math.isclose(fit["d"], d, rel_tol=1e-5))
        self.assertGreater(fit["r2"], 0.99999)

    def test_reconstruction_preserves_reported_target(self):
        rows = [{"Cs": 0.9, "D": None, "__observation_id": "obs1"}]
        observations = [{"id": "obs1", "target_availability": {"Cs": "derived", "D": "derived"}}]
        points = [{"depth": x, "chloride": y} for x, y in [(0, .8), (5, .65), (10, .5), (20, .25), (30, .1)]]

        def fake_call(**kwargs):
            import json
            payload = {"profiles": [{"observation_id": "obs1", "age_years": 5, "depth_unit": "mm", "chloride_unit": "wt.%", "points": points, "figure": "Fig. 2", "page": 4, "series": "M1", "confidence": .9, "status": "digitized"}]}
            return {"choices": [{"message": {"content": json.dumps(payload)}}]}

        result, audit = reconstruct_profile_targets("x.pdf", rows, observations, ["Cs", "D"], METHOD, fake_call)
        self.assertEqual(result[0]["Cs"], .9)
        self.assertIsInstance(result[0]["D"], float)
        self.assertEqual(audit["reconstructed_cells"], 1)
        self.assertFalse(audit["ground_truth_used"])

    def test_resolves_canonical_target_names(self):
        rows = [{"surface_chloride_wt_pct": None, "diffusion_coefficient_m2s": None, "__observation_id": "obs1"}]
        observations = [{"id": "obs1", "target_availability": {"surface_chloride_wt_pct": "derived", "diffusion_coefficient_m2s": "derived"}}]
        points = [{"depth": x, "chloride": y} for x, y in [(0, .8), (5, .65), (10, .5), (20, .25), (30, .1)]]

        def fake_call(**kwargs):
            import json
            payload = {"profiles": [{"observation_id": "obs1", "age_years": 5, "points": points, "status": "digitized"}]}
            return {"choices": [{"message": {"content": json.dumps(payload)}}]}

        result, _ = reconstruct_profile_targets(
            "x.pdf", rows, observations,
            ["surface_chloride_wt_pct", "diffusion_coefficient_m2s"], METHOD, fake_call,
        )
        self.assertIsInstance(result[0]["surface_chloride_wt_pct"], float)
        self.assertIsInstance(result[0]["diffusion_coefficient_m2s"], float)

    def test_malformed_batch_is_retried_as_individual_profiles(self):
        rows = [
            {"Cs": None, "D": None, "__observation_id": "obs1"},
            {"Cs": None, "D": None, "__observation_id": "obs2"},
        ]
        observations = [
            {"id": "obs1", "target_availability": {"Cs": "derived", "D": "derived"}},
            {"id": "obs2", "target_availability": {"Cs": "derived", "D": "derived"}},
        ]
        points = [{"depth": x, "chloride": y} for x, y in [(0, .8), (5, .65), (10, .5), (20, .25), (30, .1)]]
        calls = []

        def fake_call(**kwargs):
            import json
            calls.append(kwargs["user_prompt"])
            if len(calls) == 1:
                return {"choices": [{"message": {"content": '{"profiles":[{"observation_id":"obs1" "status":"digitized"}]}'}}]}
            observation_id = "obs1" if len(calls) == 2 else "obs2"
            payload = {"profiles": [{
                "observation_id": observation_id,
                "age_years": 5,
                "points": points,
                "status": "digitized",
            }]}
            return {"choices": [{"message": {"content": json.dumps(payload)}}]}

        result, audit = reconstruct_profile_targets(
            "x.pdf", rows, observations, ["Cs", "D"], METHOD, fake_call,
        )
        self.assertEqual(len(calls), 3)
        self.assertEqual(audit["candidate_observations"], 2)
        self.assertEqual(audit["successful_profiles"], 2)
        self.assertTrue(all(isinstance(row["Cs"], float) for row in result))
        self.assertEqual(audit["digitization_responses"][0]["status"], "parse_failed")

    def test_single_profile_parse_failure_is_audited_without_aborting(self):
        rows = [{"Cs": None, "D": None, "__observation_id": "obs1"}]
        observations = [{"id": "obs1", "target_availability": {"Cs": "derived", "D": "derived"}}]

        def fake_call(**kwargs):
            return {"choices": [{"message": {"content": "not JSON"}}]}

        result, audit = reconstruct_profile_targets(
            "x.pdf", rows, observations, ["Cs", "D"], METHOD, fake_call,
        )
        self.assertIsNone(result[0]["Cs"])
        self.assertEqual(audit["candidate_observations"], 1)
        self.assertEqual(audit["successful_profiles"], 0)
        self.assertEqual(audit["fits"][0]["status"], "unreadable")
        self.assertIn("parse_failed", audit["fits"][0]["reason"])


if __name__ == "__main__":
    unittest.main()
