"""Application configuration with safe defaults for local prototype."""

import os

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./surakshagrid.db")
SECRET_KEY = os.getenv("SECRET_KEY", "dev-prototype-secret-change-in-production")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 480

# Optional LLM API key (system runs deterministically without it)
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
