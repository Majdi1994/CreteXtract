"""Focused regression tests for model access, schema selection, and secret safety."""
import os
import tempfile
import unittest
from unittest.mock import patch

from openpyxl import Workbook

import api_logger
import llm_client
from schema_inference import infer_schema_from_excel
from version import __version__, RELEASE_VERSION


class FakeResponse:
    def __init__(self, status_code=200, payload=None, text=""):
        self.status_code = status_code
        self._payload = payload or {}
        self.text = text

    def json(self):
        return self._payload


class FailureSafetyTests(unittest.TestCase):
    def test_release_version_is_v0_1_10(self):
        self.assertEqual("0.1.10", __version__)
        self.assertEqual("v0.1.10", RELEASE_VERSION)

    def test_curated_catalog_excludes_retired_models(self):
        values = {entry["value"] for entry in llm_client.CURATED_MODELS}
        self.assertNotIn("gemini-3-pro-preview", values)
        self.assertIn("gemini-3.1-pro-preview", values)
        self.assertIn("gemini-3.7-flash", values)
        self.assertIn("gpt-5.6-terra", values)
        for entry in llm_client.CURATED_MODELS:
            self.assertEqual(entry["provider"], llm_client.get_provider_for_model(entry["value"]))

    def test_provider_error_keeps_actionable_body_without_secrets(self):
        response = FakeResponse(
            404,
            {"error": {"message": "model unavailable at ?key=secret-value", "code": "model_not_found"}},
        )
        with self.assertRaises(llm_client.LLMAPIError) as captured:
            llm_client._raise_for_api_error(response, "openai", "gpt-test")
        message = str(captured.exception)
        self.assertIn("model_not_found", message)
        self.assertIn("[REDACTED]", message)
        self.assertNotIn("secret-value", message)

    def test_gemini_key_is_sent_in_redactable_header_not_url(self):
        response = FakeResponse(
            200,
            {"candidates": [{"content": {"parts": [{"text": "OK"}]}, "finishReason": "STOP"}]},
        )
        with patch.object(llm_client, "GEMINI_API_KEY", "secret-key"), patch.object(
            llm_client.requests, "post", return_value=response
        ) as post:
            llm_client.call_gemini_api("system", "user", "gemini-test", 5)
        args, kwargs = post.call_args
        self.assertNotIn("secret-key", args[0])
        self.assertEqual("secret-key", kwargs["headers"]["x-goog-api-key"])
        self.assertEqual("[REDACTED]", api_logger._serialize_headers(kwargs["headers"])["x-goog-api-key"])

    def test_live_openai_catalog_filters_non_generation_and_shutdown_models(self):
        response = FakeResponse(
            200,
            {
                "data": [
                    {"id": "gpt-6", "created": 20, "shutdown_date": None},
                    {"id": "gpt-image-2", "created": 30, "shutdown_date": None},
                    {"id": "text-embedding-4", "created": 40, "shutdown_date": None},
                    {"id": "gpt-5-retired", "created": 10, "shutdown_date": "2026-01-01"},
                ]
            },
        )
        with patch.object(llm_client.requests, "get", return_value=response) as get:
            models = llm_client.discover_models_for_provider("openai", "secret-key")
        self.assertEqual(["gpt-6"], models)
        args, kwargs = get.call_args
        self.assertNotIn("secret-key", args[0])
        self.assertEqual("Bearer secret-key", kwargs["headers"]["Authorization"])

    def test_live_gemini_catalog_requires_generate_content(self):
        response = FakeResponse(
            200,
            {
                "models": [
                    {"name": "models/gemini-4-pro", "supportedGenerationMethods": ["generateContent"]},
                    {"name": "models/gemini-embedding", "supportedGenerationMethods": ["embedContent"]},
                ]
            },
        )
        with patch.object(llm_client.requests, "get", return_value=response):
            models = llm_client.discover_models_for_provider("gemini", "secret-key")
        self.assertEqual(["gemini-4-pro"], models)

    def test_future_model_values_preserve_provider_routing(self):
        value = llm_client.encode_model_value("openai", "gpt-6")
        self.assertEqual("openai::gpt-6", value)
        self.assertEqual(("openai", "gpt-6"), llm_client.decode_model_value(value))

    def test_preflight_uses_deterministic_parameters_required_by_pipeline(self):
        with patch.object(llm_client, "call_openai_api") as call:
            llm_client.preflight_llm("openai", "gpt-5.6-terra")
        self.assertEqual(0, call.call_args.kwargs["temperature"])

    def test_schema_uses_widest_first_row_and_preserves_locked_headers(self):
        workbook = Workbook()
        readme = workbook.active
        readme.title = "Read_Me"
        readme["A1"] = "Workbook title"
        schema = workbook.create_sheet("ASR_Fair_55")
        headers = ["source_reference", "mixture_id_in_paper", "expansion_14d_pct"]
        schema.append(headers)

        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "schema.xlsx")
            workbook.save(path)
            result = infer_schema_from_excel(path, use_cache=False)

        self.assertEqual("ASR_Fair_55", result["sourceSheet"])
        self.assertEqual(headers, [field["name"] for field in result["fields"]])
        self.assertEqual("locked_headers_v1", result["schemaVersion"])


if __name__ == "__main__":
    unittest.main()
