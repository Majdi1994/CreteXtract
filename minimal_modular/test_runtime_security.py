"""Authentication configuration tests without application data or network access."""
import unittest
from runtime_security import DEVELOPMENT_SECRET, runtime_security_settings

class RuntimeSecurityTests(unittest.TestCase):
    def production(self, **overrides):
        return {"CRETEXTRACT_ENV": "production", "JWT_SECRET": "isolated-test-fixture-01234567890123456789",
                "CORS_ORIGINS": "https://cretextract.com", **overrides}

    def test_development_retains_local_defaults(self):
        self.assertEqual((DEVELOPMENT_SECRET, ["*"]), runtime_security_settings({}))

    def test_production_accepts_explicit_settings(self):
        settings = self.production()
        self.assertEqual((settings["JWT_SECRET"], ["https://cretextract.com"]), runtime_security_settings(settings))

    def test_production_rejects_missing_secret(self):
        settings = self.production(); settings.pop("JWT_SECRET")
        with self.assertRaises(RuntimeError): runtime_security_settings(settings)

    def test_production_rejects_default_and_short_secrets(self):
        for secret in (DEVELOPMENT_SECRET, "", "short-secret"):
            with self.subTest(secret_length=len(secret)), self.assertRaises(RuntimeError):
                runtime_security_settings(self.production(JWT_SECRET=secret))

    def test_production_rejects_missing_or_wildcard_origins(self):
        for origin in ("", "*", "https://*.cretextract.com"):
            with self.subTest(origin=origin), self.assertRaises(RuntimeError):
                runtime_security_settings(self.production(CORS_ORIGINS=origin))

    def test_production_rejects_non_https_or_relative_origins(self):
        for origin in ("http://cretextract.com", "cretextract.com", "/api"):
            with self.subTest(origin=origin), self.assertRaises(RuntimeError):
                runtime_security_settings(self.production(CORS_ORIGINS=origin))

    def test_production_rejects_origin_paths_or_credentials(self):
        for origin in ("https://cretextract.com/login", "https://cretextract.com?x=1",
                       "https://cretextract.com#fragment", "https://user@cretextract.com"):
            with self.subTest(origin=origin), self.assertRaises(RuntimeError):
                runtime_security_settings(self.production(CORS_ORIGINS=origin))

    def test_origin_list_is_trimmed_and_deduplicated(self):
        settings = self.production(CORS_ORIGINS=" https://cretextract.com ,https://www.cretextract.com,https://cretextract.com " )
        self.assertEqual(["https://cretextract.com", "https://www.cretextract.com"], runtime_security_settings(settings)[1])

if __name__ == "__main__": unittest.main()
