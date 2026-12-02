import os
from pathlib import Path

from dotenv import load_dotenv

# backend/ is the base directory for backend-local paths.
BACKEND_DIR = Path(__file__).resolve().parents[2]
PROJECT_ROOT = BACKEND_DIR.parent

# Load backend/.env when it exists. Environment variables already set by
# the operating system take precedence over values in the .env file.
load_dotenv(BACKEND_DIR / ".env")

APP_NAME = os.getenv(
    "APP_NAME",
    "Sign Language Recognition API"
)

APP_VERSION = os.getenv("APP_VERSION", "0.1.0")
APP_ENV = os.getenv("APP_ENV", "development")

FEATURE_COUNT = int(os.getenv("FEATURE_COUNT", "131"))

# Model files will be stored here in a later stage.
ARTIFACTS_DIR = Path(
    os.getenv("ARTIFACTS_DIR", str(PROJECT_ROOT / "artifacts"))
).resolve()

# Read comma-separated frontend origins from the environment.
_origins = os.getenv(
    "BACKEND_CORS_ORIGINS",
    "http://localhost:5173,http://127.0.0.1:5173"
)

CORS_ORIGINS = [
    origin.strip()
    for origin in _origins.split(",")
    if origin.strip()
]

SUPPORTED_LANGUAGES = {
    "asl": "American Sign Language",
    "isl": "Indian Sign Language",
}