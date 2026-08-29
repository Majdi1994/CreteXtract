import subprocess
import unittest
from unittest.mock import patch

import pdf_converter
from run_artifacts import excel_safe_value, export_status_suffix


class PdfFallbackTests(unittest.TestCase):
    @staticmethod
    def _duplicated_markdown_table():
        rows = [
            f"| mix {index} | NWA | {2000 + index} | {index / 10:.1f} | {index / 20:.2f} |"
            for index in range(12)
        ]
        rows.extend([rows[4], rows[7]])
        return (
            "Marine concrete chloride diffusion source conversion quality audit. " * 4
            + "\n| mixture | aggregate | density | D | Cs |\n"
            + "|---|---|---:|---:|---:|\n"
            + "\n".join(rows)
        )

    def test_duplicate_audit_flags_two_repeated_numeric_rows(self):
        audit = pdf_converter.markdown_table_duplicate_audit(
            self._duplicated_markdown_table()
        )
        self.assertEqual(audit["duplicate_rows"], 2)
        self.assertEqual(audit["suspicious_blocks"], 1)

    @patch("pdf_converter.set_surya_cache")
    @patch("pdf_converter.get_surya_cache")
    @patch("pdf_converter._convert_with_pdftotext")
    def test_cached_corrupt_markdown_is_replaced_by_compatible_layout(
        self, local, cache_get, cache_set
    ):
        network = self._duplicated_markdown_table()
        local_text = network.replace("|", " ").replace(
            " mix 4   NWA   2004   0.4   0.20 ", ""
        ).replace(" mix 7   NWA   2007   0.7   0.35 ", "")
        cache_get.return_value = network
        local.return_value = local_text
        selected = pdf_converter.convert_pdf_to_text("paper.pdf", use_cache=True)
        self.assertEqual(selected, local_text)
        local.assert_called_once()
        cache_set.assert_called_once_with("paper.pdf", local_text)

    @patch("pdf_converter._convert_with_pypdf", side_effect=RuntimeError("no pypdf"))
    @patch("pdf_converter._convert_with_pymupdf", return_value="unrelated " * 80)
    @patch("pdf_converter._convert_with_pdftotext", side_effect=FileNotFoundError("pdftotext"))
    def test_suspicious_conversion_without_compatible_layout_fails_closed(
        self, _pdftotext, _pymupdf, _pypdf
    ):
        with self.assertRaisesRegex(RuntimeError, "SOURCE_CONVERSION_QUALITY_FAILURE"):
            pdf_converter._arbitrate_conversion_content(
                "paper.pdf", self._duplicated_markdown_table()
            )

    @patch("pdf_converter._convert_with_pypdf")
    @patch("pdf_converter._convert_with_pymupdf")
    @patch("pdf_converter._convert_with_pdftotext", side_effect=FileNotFoundError("pdftotext"))
    def test_arbitration_uses_pymupdf_when_pdftotext_is_unavailable(
        self, _pdftotext, pymupdf, pypdf
    ):
        network = self._duplicated_markdown_table()
        local_text = network.replace("|", " ")
        pymupdf.return_value = local_text
        selected, audit = pdf_converter._arbitrate_conversion_content(
            "paper.pdf", network
        )
        self.assertEqual(selected, local_text)
        self.assertEqual(audit["selected_route"], "pymupdf_layout")
        pypdf.assert_not_called()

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
