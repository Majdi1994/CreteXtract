import unittest

from figure_value_recovery import recover_figure_only_targets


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


if __name__ == "__main__":
    unittest.main()
