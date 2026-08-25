import math
import unittest

import numpy as np
from scipy.special import erfc

from profile_reconstruction import (
    fit_fick_profile,
    parse_reconstruction_method,
    reconstruct_profile_targets,
)


METHOD = "fick_1d_erfc; c0=0; convection_zone_mm=0; weighting=uniform; min_points=4; min_r2=0.90"


class ProfileReconstructionTests(unittest.TestCase):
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


if __name__ == "__main__":
    unittest.main()
