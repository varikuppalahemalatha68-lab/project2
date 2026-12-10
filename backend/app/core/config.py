"""Application configuration with safe defaults for local prototype and cloud deployment."""

import os
import secrets

_default_db = "sqlite:////tmp/surakshagrid.db" if os.getenv("VERCEL") else "sqlite:///./surakshagrid.db"
DATABASE_URL = os.getenv("DATABASE_URL", _default_db)

# Use environment SECRET_KEY; in serverless/prod without an explicit key, generate a strong ephemeral key
_env_secret = os.getenv("SECRET_KEY", "").strip()
if _env_secret:
    SECRET_KEY = _env_secret
elif os.getenv("VERCEL") or os.getenv("ENV") == "production":
    SECRET_KEY = secrets.token_urlsafe(48)
else:
    SECRET_KEY = "dev-local-secret-do-not-use-in-production"

ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "480"))

ALLOWED_ORIGINS = [
    origin.strip()
    for origin in os.getenv(
        "ALLOWED_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173",
    ).split(",")
    if origin.strip()
]

RATE_LIMIT_ENABLED = os.getenv("RATE_LIMIT_ENABLED", "true").lower() == "true"

# Optional LLM API key (system runs deterministically without it)
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
