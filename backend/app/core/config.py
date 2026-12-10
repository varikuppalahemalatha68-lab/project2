"""Application configuration with safe defaults for local prototype and cloud deployment."""

import os

_default_db = "sqlite:////tmp/surakshagrid.db" if os.getenv("VERCEL") else "sqlite:///./surakshagrid.db"
DATABASE_URL = os.getenv("DATABASE_URL", _default_db)
SECRET_KEY = os.getenv("SECRET_KEY", "dev-prototype-secret-change-in-production")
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
