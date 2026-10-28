import math
import unittest

from figure_value_recovery import (
    recover_figure_only_targets,
    recover_figure_only_targets_batched,
)


class FigureValueRecoveryTests(unittest.TestCase):
    def test_recovers_numeric_targets_without_overwriting_reported_values(self):
        rows = [{"cs": 0.5, "d": None, "__observation_id": "obs_1"}]
        observations = [{
            "id": "obs_1",
            "desc": "M1 at five years",
            "evidence": [{"kind": "figure", "label": "Figure 3"}],
            "target_availability": {"cs": "figure_only", "d": "figure_only"},
        }]

        def fake_call(**kwargs):
            return {"choices": [{"message": {"content": (
                '{"recoveries":[{"observation_id":"obs_1",'
                '"values":{"cs":0.7,"d":2.4e-12},"figure":"Figure 3",'
                '"page":6,"confidence":0.9,"status":"recovered"}]}'
            )}}]}

        recovered, audit = recover_figure_only_targets(
            "unused.pdf", rows, observations, ["cs", "d"], fake_call
        )
        self.assertEqual(recovered[0]["cs"], 0.5)
        self.assertEqual(recovered[0]["d"], 2.4e-12)
        self.assertEqual(
            recovered[0]["__target_provenance"],
            {"d": "direct_figure_reported"},
        )
        self.assertEqual(audit["recovered_cells"], 1)
        self.assertFalse(audit["profile_fitting_authorized"])

    def test_rejects_non_numeric_recovery(self):
        rows = [{"cs": None, "__observation_id": "obs_1"}]
        observations = [{
            "id": "obs_1",
            "target_availability": {"cs": "figure_only"},
        }]

        def fake_call(**kwargs):
            return {"choices": [{"message": {"content": (
                '{"recoveries":[{"observation_id":"obs_1",'
                '"values":{"cs":"approximately 0.5"},"status":"unreadable"}]}'
            )}}]}

        recovered, audit = recover_figure_only_targets(
            "unused.pdf", rows, observations, ["cs"], fake_call
        )
        self.assertIsNone(recovered[0]["cs"])
        self.assertEqual(audit["recovered_cells"], 0)

    def test_normalizes_explicit_diffusion_axis_multiplier(self):
        rows = [{"d": None, "__observation_id": "obs_1"}]
        observations = [{"id": "obs_1", "target_availability": {"d": "figure_only"}}]

        def fake_call(**kwargs):
            return {"choices": [{"message": {"content": (
                '{"recoveries":[{"observation_id":"obs_1","values":{"d":{'
                '"source_value":3.4,"source_multiplier":1e-12,'
                '"source_unit":"x10^-12 m2/s","multiplier_evidence":"Figure 3 y-axis"}},'
                '"figure":"Figure 3","status":"recovered"}]}'
            )}}]}

        recovered, audit = recover_figure_only_targets(
            "unused.pdf", rows, observations, ["d"], fake_call
        )
        self.assertTrue(math.isclose(recovered[0]["d"], 3.4e-12, rel_tol=1e-12))
        self.assertEqual(
            recovered[0]["__target_provenance"]["d"],
            "direct_figure_reported",
        )
        self.assertEqual(audit["normalization_records"][0]["source_value"], 3.4)
        self.assertEqual(audit["normalization_records"][0]["source_multiplier"], 1e-12)

    def test_quarantines_unscaled_diffusion_value(self):
        rows = [{"d": None, "__observation_id": "obs_1"}]
        observations = [{"id": "obs_1", "target_availability": {"d": "figure_only"}}]

        def fake_call(**kwargs):
            return {"choices": [{"message": {"content": (
                '{"recoveries":[{"observation_id":"obs_1",'
                '"values":{"d":3.4},"status":"recovered"}]}'
            )}}]}

        recovered, audit = recover_figure_only_targets(
            "unused.pdf", rows, observations, ["d"], fake_call
        )
        self.assertIsNone(recovered[0]["d"])
        self.assertEqual(audit["normalization_records"][0]["status"], "quarantined")

    def test_accepts_unity_multiplier_without_redundant_scale_evidence(self):
        rows = [{"cs": None, "__observation_id": "obs_1"}]
        observations = [{"id": "obs_1", "target_availability": {"cs": "figure_only"}}]

        def fake_call(**kwargs):
            return {"choices": [{"message": {"content": (
                '{"recoveries":[{"observation_id":"obs_1","values":{"cs":{'
                '"source_value":0.3,"source_multiplier":1,'
                '"source_unit":"% W concrete","multiplier_evidence":""}},'
                '"figure":"Figure 4","status":"recovered"}]}'
            )}}]}

        recovered, audit = recover_figure_only_targets(
            "unused.pdf", rows, observations, ["cs"], fake_call
        )
        self.assertEqual(recovered[0]["cs"], 0.3)
        record = audit["normalization_records"][0]
        self.assertEqual(record["status"], "normalized")
        self.assertIn("unity multiplier", record["multiplier_evidence"])

    def test_batches_large_figure_recovery_workloads(self):
        rows = [
            {"cs": None, "__observation_id": f"obs_{index}"}
            for index in range(1, 6)
        ]
        observations = [
            {"id": f"obs_{index}", "target_availability": {"cs": "figure_only"}}
            for index in range(1, 6)
        ]
        calls = []

        def fake_call(**kwargs):
            calls.append(kwargs)
            prompt = kwargs["user_prompt"]
            ids = [
                f"obs_{index}" for index in range(1, 6)
                if f'"observation_id": "obs_{index}"' in prompt
            ]
            payload = {
                "recoveries": [
                    {
                        "observation_id": observation_id,
                        "values": {"cs": 0.1 * position},
                        "figure": "Figure 1",
                        "status": "recovered",
                    }
                    for position, observation_id in enumerate(ids, start=1)
                ]
            }
            return {"choices": [{"message": {"content": __import__("json").dumps(payload)}}]}

        recovered, audit = recover_figure_only_targets_batched(
            "unused.pdf", rows, observations, ["cs"], fake_call, batch_size=2
        )
        self.assertEqual(len(calls), 3)
        self.assertEqual(audit["batch_count"], 3)
        self.assertEqual(audit["candidate_observations"], 5)
        self.assertEqual(audit["recovered_cells"], 5)
        self.assertTrue(all(row["cs"] is not None for row in recovered))


if __name__ == "__main__":
    unittest.main()
