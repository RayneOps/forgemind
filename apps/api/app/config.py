import os
from pathlib import Path

BASE_DIR = Path(__file__).parent.parent

class Settings:
    # Branding — configurable, never hardcoded throughout codebase
    PRODUCT_NAME: str = os.getenv("PRODUCT_NAME", "ForgeMind AI")
    PRODUCT_TAGLINE: str = os.getenv("PRODUCT_TAGLINE", "AI-Native Engineering Workstation")

    # Database
    DATABASE_URL: str = os.getenv("DATABASE_URL", f"sqlite:///{BASE_DIR}/development.db")

    # Auth
    SECRET_KEY: str = os.getenv("SECRET_KEY", "dev-secret-change-in-production-32chars!")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24 hours

    # AI Providers (never exposed to frontend)
    ANTHROPIC_API_KEY: str = os.getenv("ANTHROPIC_API_KEY", "")
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    DEFAULT_AI_PROVIDER: str = os.getenv("DEFAULT_AI_PROVIDER", "openai")
    DEFAULT_MODEL: str = os.getenv("DEFAULT_MODEL", "gpt-4o-mini")

    # Storage
    UPLOAD_DIR: Path = BASE_DIR / "uploads"
    ARTIFACTS_DIR: Path = BASE_DIR / "artifacts"
    MAX_UPLOAD_SIZE_MB: int = 50

    # Execution
    GCC_PATH: str = os.getenv("GCC_PATH", "gcc")
    GPP_PATH: str = os.getenv("GPP_PATH", "g++")
    WORKER_TIMEOUT_SECONDS: int = 120
    SANDBOX_TEMP_DIR: Path = BASE_DIR / "sandbox_tmp"

    # CORS
    ALLOWED_ORIGINS: list = [url for url in ("http://localhost:3000", "http://127.0.0.1:3000")
        if url in os.getenv("ALLOWED_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000").split(",")] + (["http://127.0.0.1:3127"] if os.getenv("CORE_BROWSER_TEST") == "1" else [])

settings = Settings()

# Ensure directories exist
for d in [settings.UPLOAD_DIR, settings.ARTIFACTS_DIR, settings.SANDBOX_TEMP_DIR]:
    d.mkdir(parents=True, exist_ok=True)
