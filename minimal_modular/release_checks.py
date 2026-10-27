"""Run production release regressions with all outbound socket connections disabled."""
import socket
import unittest
from unittest.mock import patch

MODULES = [
    "test_failure_safety", "test_row_integrity", "test_controlled_reconstruction",
    "test_evidence_router", "test_figure_value_recovery", "test_pdf_fallback",
    "test_precision_and_manifest_controls", "test_profile_reconstruction",
    "test_target_aware_regression", "test_validation_grounding_v2",
    "test_release_contract", "test_runtime_security",
]

if __name__ == "__main__":
    with patch.object(socket.socket, "connect", side_effect=AssertionError("Network disabled during release checks")):
        suite = unittest.defaultTestLoader.loadTestsFromNames(MODULES)
        result = unittest.TextTestRunner(verbosity=2).run(suite)
    raise SystemExit(0 if result.wasSuccessful() else 1)
