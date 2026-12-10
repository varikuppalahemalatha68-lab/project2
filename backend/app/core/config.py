"""Application configuration with safe defaults for local prototype."""

import os

_default_db = "sqlite:////tmp/surakshagrid.db" if os.getenv("VERCEL") else "sqlite:///./surakshagrid.db"
DATABASE_URL = os.getenv("DATABASE_URL", _default_db)
SECRET_KEY = os.getenv("SECRET_KEY", "dev-prototype-secret-change-in-production")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 480

# Optional LLM API key (system runs deterministically without it)
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
