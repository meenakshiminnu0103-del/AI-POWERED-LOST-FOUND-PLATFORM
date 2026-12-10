"""Application configuration for FindIt backend."""
import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


class Settings:
    APP_NAME: str = "FindIt - Smart Lost & Found Platform"
    HOST: str = os.getenv("BACKEND_HOST", "0.0.0.0")
    PORT: int = int(os.getenv("BACKEND_PORT", "8000"))
    FRONTEND_ORIGIN: str = os.getenv("FRONTEND_ORIGIN", "http://localhost:5173")

    JWT_SECRET: str = os.getenv("JWT_SECRET", "findit-local-dev-secret-change-in-production")
    TOKEN_TTL_SECONDS: int = 60 * 60 * 24  # 24 hours

    DATA_DIR: Path = BASE_DIR / "backend" / "data"
    UPLOAD_DIR: Path = BASE_DIR / "backend" / "uploads"
    DATABASE_PATH: Path = Path(os.getenv("DATABASE_PATH", str(DATA_DIR / "findit.db")))

    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "").strip()
    OPENAI_VISION_MODEL: str = os.getenv("OPENAI_VISION_MODEL", "gpt-4o-mini")
    OPENAI_CHAT_MODEL: str = os.getenv("OPENAI_CHAT_MODEL", "gpt-4o-mini")
    OPENAI_EMBEDDING_MODEL: str = os.getenv("OPENAI_EMBEDDING_MODEL", "text-embedding-3-small")

    MAX_UPLOAD_BYTES: int = 5 * 1024 * 1024  # 5 MB
    ALLOWED_IMAGE_TYPES: set[str] = {"image/jpeg", "image/png", "image/webp", "image/svg+xml"}

    # Configurable matching weights
    MATCH_WEIGHTS: dict[str, float] = {
        "image": float(os.getenv("MATCH_WEIGHT_IMAGE", "0.25")),
        "description": float(os.getenv("MATCH_WEIGHT_DESCRIPTION", "0.35")),
        "category": float(os.getenv("MATCH_WEIGHT_CATEGORY", "0.15")),
        "location": float(os.getenv("MATCH_WEIGHT_LOCATION", "0.15")),
        "time": float(os.getenv("MATCH_WEIGHT_TIME", "0.10")),
    }

    @property
    def is_openai_configured(self) -> bool:
        return bool(self.OPENAI_API_KEY and self.OPENAI_API_KEY.startswith("sk-"))

    @property
    def execution_mode(self) -> str:
        return "live_openai" if self.is_openai_configured else "demo_simulated"


settings = Settings()
settings.DATA_DIR.mkdir(parents=True, exist_ok=True)
settings.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
(settings.UPLOAD_DIR / "demo").mkdir(parents=True, exist_ok=True)
