"""Regressions for v0.1.9 production precision and manifest controls."""

import json
import os
import tempfile
import unittest

import pandas as pd

from observation_manifest import (
    ObservationSpec,
    _collapse_identity_aliases,
    _partition_by_scope,
)
from output_serialization import write_records_json


class PrecisionAndManifestControlTests(unittest.TestCase):
    def test_record_json_preserves_tiny_diffusion_coefficients(self):
        values = [3.77e-12, 1.0e-16, 9.99999999999999e-9]
        frame = pd.DataFrame({"D": values, "Cs": [4.59, 0.2, 1.0]})
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "validated_data.json")
            write_records_json(frame, path)
            with open(path, "r", encoding="utf-8") as handle:
                records = json.load(handle)
        restored = [record["D"] for record in records]
        self.assertTrue(all(value != 0 for value in restored))
        for expected, actual in zip(values, restored):
            self.assertAlmostEqual(expected, actual, delta=abs(expected) * 1e-14)

    def test_figure_panel_locator_is_not_a_second_profile_identity(self):
        base = {
            "scope": {"nominal_exposure_years": 1.425},
            "target_availability": {"Cs": "derived", "D": "reported"},
        }
        observations = [
            ObservationSpec(
                observation_id="",
                declared_id="F0-520d",
                descriptor="F0 concrete, 520 days",
                dimensions={
                    "mixture_id": "F0",
                    "exposure_zone": "tidal",
                    "duration_id": "520 d",
                    "profile_id": "F0-520d",
                },
                evidence=[],
                **base,
            ),
            ObservationSpec(
                observation_id="",
                declared_id="F0_520d",
                descriptor="F0 concrete, 520 days",
                dimensions={
                    "mixture_id": "F0",
                    "exposure_zone": "tidal",
                    "duration_id": "520d",
                    "profile_id": "Figure A1(a) 520d",
                },
                evidence=[],
                **base,
            ),
        ]
        kept, aliases = _collapse_identity_aliases(observations)
        self.assertEqual(1, len(kept))
        self.assertEqual(1, len(aliases))

    def test_one_year_360_day_campaign_is_in_scope_but_359_is_not(self):
        def observation(years):
            return ObservationSpec(
                observation_id="",
                declared_id=str(years),
                descriptor="campaign",
                dimensions={},
                scope={"nominal_exposure_years": years},
                evidence=[],
                target_availability={},
            )

        eligible, excluded, unresolved = _partition_by_scope(
            [observation(0.986), observation(359 / 365)],
            {"nominal_exposure_years": {"min": 1}},
        )
        self.assertEqual(1, len(eligible))
        self.assertEqual(1, len(excluded))
        self.assertEqual([], unresolved)

    def test_eligible_binder_alias_union_does_not_create_scope_failure(self):
        common = {
            "observation_id": "",
            "descriptor": "same profile",
            "dimensions": {
                "mixture_id": "F0",
                "exposure_zone": "tidal",
                "duration_id": "520d",
                "profile_id": "F0-520d",
            },
            "evidence": [],
            "target_availability": {},
        }
        left = ObservationSpec(
            declared_id="table",
            scope={"binder_constituents": ["portland_cement"]},
            **common,
        )
        right = ObservationSpec(
            declared_id="figure",
            scope={"binder_constituents": ["portland_cement", "fly_ash"]},
            **common,
        )
        kept, aliases = _collapse_identity_aliases([left, right])
        self.assertEqual(1, len(aliases))
        eligible, excluded, unresolved = _partition_by_scope(
            kept,
            {
                "binder_constituents": {
                    "allowed_subset": ["portland_cement", "fly_ash", "ggbfs"]
                }
            },
        )
        self.assertEqual(1, len(eligible))
        self.assertEqual([], excluded)
        self.assertEqual([], unresolved)

    def test_explicit_zero_tolerance_overrides_calendar_year_exception(self):
        eligible, excluded, _ = _partition_by_scope(
            [
                ObservationSpec(
                    observation_id="",
                    declared_id="360d",
                    descriptor="campaign",
                    dimensions={},
                    scope={"nominal_exposure_years": 360 / 365},
                    evidence=[],
                    target_availability={},
                )
            ],
            {"nominal_exposure_years": {"min": 1, "min_tolerance": 0}},
        )
        self.assertEqual([], eligible)
        self.assertEqual(1, len(excluded))

    def test_binder_alias_union_remains_fail_closed_for_disallowed_constituent(self):
        common = {
            "observation_id": "",
            "descriptor": "same profile",
            "dimensions": {
                "mixture_id": "F0",
                "exposure_zone": "tidal",
                "duration_id": "520d",
                "profile_id": "F0-520d",
            },
            "evidence": [],
            "target_availability": {},
        }
        left = ObservationSpec(
            declared_id="table",
            scope={"binder_constituents": ["portland_cement"]},
            **common,
        )
        right = ObservationSpec(
            declared_id="figure",
            scope={"binder_constituents": ["portland_cement", "silica_fume"]},
            **common,
        )
        kept, aliases = _collapse_identity_aliases([left, right])
        self.assertEqual(1, len(aliases))
        eligible, excluded, unresolved = _partition_by_scope(
            kept,
            {
                "binder_constituents": {
                    "allowed_subset": ["portland_cement", "fly_ash", "ggbfs"]
                }
            },
        )
        self.assertEqual([], eligible)
        self.assertEqual(1, len(excluded))
        self.assertEqual([], unresolved)


if __name__ == "__main__":
    unittest.main()
