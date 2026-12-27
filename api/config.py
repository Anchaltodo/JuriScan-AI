"""Environment-driven configuration for VeriClause."""
import os
import secrets
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


def _load_dotenv_if_present() -> None:
    env_path = BASE_DIR / ".env"
    if not env_path.exists():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        os.environ.setdefault(key, value)


_load_dotenv_if_present()

APP_NAME = os.getenv("APP_NAME", "VeriClause")
APP_VERSION = os.getenv("APP_VERSION", "2.0.0")
APP_ENV = os.getenv("APP_ENV", "development")

# Database path (SQLite file, excluded from Git)
DEFAULT_DB_PATH = BASE_DIR / "vericlause.db"
DATABASE_PATH = Path(os.getenv("DATABASE_PATH", str(DEFAULT_DB_PATH)))

# JWT signing secret: read from env, or generate an ephemeral CSPRNG secret for local dev
_configured_secret = os.getenv("JWT_SECRET_KEY", "").strip()
JWT_SECRET_KEY = _configured_secret if _configured_secret else secrets.token_urlsafe(48)
JWT_SECRET_IS_EPHEMERAL = not bool(_configured_secret)
JWT_EXPIRE_MINUTES = int(os.getenv("JWT_EXPIRE_MINUTES", str(60 * 24)))

# CORS origins
_raw_origins = os.getenv(
    "CORS_ORIGINS",
    "http://localhost:5173,http://127.0.0.1:5173,http://localhost:8000,http://127.0.0.1:8000",
)
CORS_ORIGINS = [origin.strip() for origin in _raw_origins.split(",") if origin.strip()]

# Upload constraints
MAX_UPLOAD_MB = int(os.getenv("MAX_UPLOAD_MB", "15"))
MAX_UPLOAD_BYTES = MAX_UPLOAD_MB * 1024 * 1024
ALLOWED_EXTENSIONS = {".pdf", ".txt", ".md"}

# Optional OCR executable override
TESSERACT_CMD = os.getenv("TESSERACT_CMD", "").strip()

# Model directory
MODEL_PATH = BASE_DIR / "models" / "legal_ner_model"
SAMPLES_DIR = BASE_DIR / "samples"
FRONTEND_DIST_DIR = BASE_DIR / "frontend" / "dist"
