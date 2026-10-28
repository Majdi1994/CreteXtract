"""Validate service authentication and browser origins before application startup."""
from urllib.parse import urlsplit

DEVELOPMENT_SECRET = "cretextract-dev-secret-key-change-in-production"

def runtime_security_settings(environment):
    production = environment.get("CRETEXTRACT_ENV", "development").strip().lower() == "production"
    secret = environment.get("JWT_SECRET", DEVELOPMENT_SECRET)
    origins = [item.strip() for item in environment.get("CORS_ORIGINS", "*").split(",") if item.strip()]
    if production:
        if len(secret) < 32 or secret == DEVELOPMENT_SECRET:
            raise RuntimeError("Production requires a dedicated JWT_SECRET of at least 32 characters")
        if not origins:
            raise RuntimeError("Production requires explicit CORS_ORIGINS")
        for origin in origins:
            parsed = urlsplit(origin)
            if (parsed.scheme != "https" or not parsed.hostname or parsed.username is not None
                    or parsed.password is not None or parsed.path or parsed.query or parsed.fragment
                    or "*" in origin):
                raise RuntimeError("Production CORS_ORIGINS must contain explicit HTTPS origins")
    return secret, list(dict.fromkeys(origins)) if origins else ["*"]
