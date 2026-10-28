"""Release API contracts exercised against an isolated, persistent SQLite database.

No production database or provider credential is read. Network calls are blocked.
These checks verify local application behavior, not live provider access.
"""
import importlib.util
import os
from pathlib import Path
import shutil
import socket
import sys
import tempfile
import unittest
from unittest.mock import patch


class ReleaseContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(prefix="cretextract-release-contract-")
        cls.root = Path(cls.temp.name)
        source = Path(__file__).resolve().parent
        for name in (
            "server.py", "cache_utils.py", "config.py", "llm_client.py",
            "api_logger.py", "version.py", "runtime_security.py",
        ):
            shutil.copy2(source / name, cls.root / name)
        cls.environment = patch.dict(os.environ, {
            **{f"{provider}_API_KEY": "" for provider in (
                "OPENAI", "GEMINI", "ANTHROPIC", "DEEPSEEK", "DATALAB",
            )},
            "JWT_SECRET": "release-contract-fixture-only-01234567890123456789",
            "CORS_ORIGINS": "https://release-check.invalid",
            "SKIP_LLM_PREFLIGHT": "0",
        })
        cls.environment.start()
        cls.network = patch.object(
            socket.socket, "connect",
            side_effect=AssertionError("Network access is forbidden in release contract tests"),
        )
        cls.network.start()
        cls.original_path = list(sys.path)
        spec = importlib.util.spec_from_file_location(
            "_release_contract_server", cls.root / "server.py"
        )
        cls.server = importlib.util.module_from_spec(spec)
        try:
            spec.loader.exec_module(cls.server)
        except BaseException:
            cls.network.stop()
            cls.environment.stop()
            cls.temp.cleanup()
            sys.path[:] = cls.original_path
            raise
        cls.client = cls.server.app.test_client()

    @classmethod
    def tearDownClass(cls):
        cls.network.stop()
        cls.environment.stop()
        sys.path[:] = cls.original_path
        cls.temp.cleanup()

    def test_health_reports_release_identity(self):
        response = self.client.get("/health")
        self.assertEqual(200, response.status_code)
        self.assertEqual("CreteXtract", response.json["application"])
        self.assertEqual(self.server.RELEASE_VERSION, response.json["version"])
        self.assertEqual(self.server.__version__, response.json["semver"])

    def test_catalog_contains_each_supported_provider(self):
        response = self.client.get("/config/llm-models")
        self.assertEqual(200, response.status_code)
        self.assertEqual(
            {"openai", "gemini", "anthropic", "deepseek"},
            {entry["provider"] for entry in response.json},
        )

    def test_refresh_rejects_missing_and_invalid_authentication(self):
        for headers in ({}, {"Authorization": "Bearer invalid-release-test-token"}):
            with self.subTest(headers_present=bool(headers)):
                response = self.client.post("/config/llm-models/refresh", headers=headers)
                self.assertEqual(401, response.status_code)

    def test_authenticated_refresh_explicitly_reports_fallbacks(self):
        account = self.client.post("/signup", json={
            "email": "release-contract@example.invalid",
            "password": "isolated-release-contract-password",
        })
        self.assertEqual(201, account.status_code)
        response = self.client.post("/config/llm-models/refresh", headers={
            "Authorization": "Bearer " + account.json["token"],
        })
        self.assertEqual(200, response.status_code)
        self.assertEqual([], response.json["liveProviders"])
        self.assertEqual(
            {"openai", "gemini", "anthropic", "deepseek"},
            set(response.json["fallbackProviders"]),
        )
        self.assertTrue(response.json["models"])
        self.assertTrue(all(model["source"] == "curated" for model in response.json["models"]))

    def test_stored_credentials_override_environment_credentials(self):
        key = "OPENAI_API_KEY"
        user_id = "release-contract-config-user"
        connection = self.server.get_db()
        try:
            previous = connection.execute(
                "SELECT value FROM config WHERE key = ? AND user_id IS NULL", (key,)
            ).fetchone()
            connection.execute(
                "UPDATE config SET value = ? WHERE key = ? AND user_id IS NULL",
                ("global-fixture", key),
            )
            connection.execute(
                "INSERT INTO config (key, user_id, value) VALUES (?, ?, ?)",
                (key, user_id, "user-fixture"),
            )
            connection.commit()
            with patch.dict(os.environ, {key: "environment-fixture"}):
                self.assertEqual("user-fixture", self.server.get_api_key_from_config(key, user_id))
                self.assertEqual("global-fixture", self.server.get_api_key_from_config(key))
                connection.execute(
                    "UPDATE config SET value = '' WHERE key = ? AND user_id IS NULL", (key,)
                )
                connection.commit()
                self.assertEqual("environment-fixture", self.server.get_api_key_from_config(key))
        finally:
            connection.execute("DELETE FROM config WHERE key = ? AND user_id = ?", (key, user_id))
            connection.execute(
                "UPDATE config SET value = ? WHERE key = ? AND user_id IS NULL",
                (previous["value"] if previous else "", key),
            )
            connection.commit()
            connection.close()

    def test_error_column_upgrade_preserves_existing_runs(self):
        connection = self.server.get_db()
        connection.execute("ALTER TABLE runs DROP COLUMN error_message")
        connection.execute(
            "INSERT INTO runs (id, name, status) VALUES (?, ?, ?)",
            ("release-contract-existing-run", "Preserved release fixture", "completed"),
        )
        connection.commit()
        connection.close()
        self.server.init_db()
        self.server.init_db()
        connection = self.server.get_db()
        try:
            row = connection.execute(
                "SELECT name, status, error_message FROM runs WHERE id = ?",
                ("release-contract-existing-run",),
            ).fetchone()
            self.assertEqual("Preserved release fixture", row["name"])
            self.assertEqual("completed", row["status"])
            self.assertIsNone(row["error_message"])
        finally:
            connection.close()


if __name__ == "__main__":
    unittest.main()
