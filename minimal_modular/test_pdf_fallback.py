import subprocess
import unittest
from unittest.mock import patch

import pdf_converter
from run_artifacts import export_status_suffix


class PdfFallbackTests(unittest.TestCase):
    @patch("pdf_converter.set_surya_cache")
    @patch("pdf_converter.get_surya_cache", return_value=None)
    @patch("pdf_converter._convert_with_pdftotext", return_value="x" * 200)
    @patch("pdf_converter._convert_with_surya", side_effect=TimeoutError("Polling timed out"))
    def test_surya_timeout_uses_local_fallback(self, _surya, local, _cache_get, cache_set):
        text = pdf_converter.convert_pdf_to_text("paper.pdf", use_cache=True)
        self.assertEqual(text, "x" * 200)
        local.assert_called_once()
        cache_set.assert_called_once_with("paper.pdf", "x" * 200)

    @patch("pdf_converter.get_surya_cache", return_value=None)
    @patch("pdf_converter._convert_with_pdftotext", side_effect=subprocess.TimeoutExpired("pdftotext", 1))
    @patch("pdf_converter._convert_with_surya", side_effect=TimeoutError("Polling timed out"))
    def test_all_conversion_routes_fail_closed(self, _surya, _local, _cache_get):
        with self.assertRaisesRegex(RuntimeError, "Surya attempt 1 failed.*pdftotext fallback failed"):
            pdf_converter.convert_pdf_to_text("paper.pdf", use_cache=True)

    def test_export_suffix_reflects_terminal_status(self):
        self.assertEqual(export_status_suffix("completed"), "complete")
        self.assertEqual(export_status_suffix("completed_with_review"), "complete_with_review")
        self.assertEqual(export_status_suffix("failed"), "failed")
        self.assertEqual(export_status_suffix("aborted"), "aborted")


if __name__ == "__main__":
    unittest.main()
