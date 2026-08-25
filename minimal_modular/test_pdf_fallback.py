import subprocess
import unittest
from unittest.mock import patch

import pdf_converter
from run_artifacts import excel_safe_value, export_status_suffix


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
    @patch("pdf_converter._convert_with_pypdf", side_effect=RuntimeError("no pypdf"))
    @patch("pdf_converter._convert_with_pymupdf", side_effect=RuntimeError("no pymupdf"))
    @patch("pdf_converter._convert_with_pdftotext", side_effect=subprocess.TimeoutExpired("pdftotext", 1))
    @patch("pdf_converter._convert_with_surya", side_effect=TimeoutError("Polling timed out"))
    def test_all_conversion_routes_fail_closed(self, _surya, _pdftotext, _pymupdf, _pypdf, _cache_get):
        with self.assertRaisesRegex(RuntimeError, "Surya attempt 1 failed.*pypdf fallback failed"):
            pdf_converter.convert_pdf_to_text("paper.pdf", use_cache=True)

    @patch("pdf_converter.set_surya_cache")
    @patch("pdf_converter.get_surya_cache", return_value=None)
    @patch("pdf_converter._convert_with_pymupdf", return_value="y" * 250)
    @patch("pdf_converter._convert_with_pdftotext", side_effect=FileNotFoundError("pdftotext"))
    @patch("pdf_converter._convert_with_surya", side_effect=TimeoutError("Polling timed out"))
    def test_missing_pdftotext_uses_pymupdf(self, _surya, _pdftotext, pymupdf, _cache_get, cache_set):
        text = pdf_converter.convert_pdf_to_text("paper.pdf", use_cache=True)
        self.assertEqual(text, "y" * 250)
        pymupdf.assert_called_once_with("paper.pdf")
        cache_set.assert_called_once_with("paper.pdf", "y" * 250)

    def test_export_suffix_reflects_terminal_status(self):
        self.assertEqual(export_status_suffix("completed"), "complete")
        self.assertEqual(export_status_suffix("completed_with_review"), "complete_with_review")
        self.assertEqual(export_status_suffix("failed"), "failed")
        self.assertEqual(export_status_suffix("aborted"), "aborted")

    def test_excel_value_removes_control_characters_and_limits_length(self):
        value = "before\x00middle\x0bafter" + ("z" * 40000)
        cleaned = excel_safe_value(value)
        self.assertNotIn("\x00", cleaned)
        self.assertNotIn("\x0b", cleaned)
        self.assertEqual(len(cleaned), 32767)


if __name__ == "__main__":
    unittest.main()
