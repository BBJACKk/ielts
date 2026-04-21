import os
from pathlib import Path
from dotenv import load_dotenv

APP_DIR = Path(__file__).resolve().parent
BASE_DIR = APP_DIR.parent
load_dotenv(BASE_DIR / ".env")

APP_NAME = "IELTS AI Coach API"
APP_VERSION = "1.0.0"
APP_ENV = os.getenv("APP_ENV", "development")

DATA_DIR = APP_DIR / "data"
UPLOAD_DIR = DATA_DIR / "uploads"
KNOWLEDGE_DIR = DATA_DIR / "knowledge"

UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
KNOWLEDGE_DIR.mkdir(parents=True, exist_ok=True)

DB_PATH = BASE_DIR / "ielts_ai_coach.db"
DATABASE_URL = os.getenv("DATABASE_URL")

AUTO_CREATE_TABLES = os.getenv("AUTO_CREATE_TABLES", "false").lower() == "true"

CORS_ORIGINS = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "http://localhost:3001",
    "http://127.0.0.1:3001",
    "http://localhost:3002",
    "http://127.0.0.1:3002",
]
CORS_ORIGIN_REGEX = os.getenv(
    "CORS_ORIGIN_REGEX",
    r"https://.*\.vercel\.app|http://(localhost|127\.0\.0\.1|10\.\d+\.\d+\.\d+):\d+",
)

LLM_PROVIDER = os.getenv("LLM_PROVIDER", "zhipu")

ZHIPU_API_KEY = os.getenv("ZHIPU_API_KEY", "")
ZHIPU_MODEL = os.getenv("ZHIPU_MODEL", "glm-5.1")
LLM_TIMEOUT_SECONDS = float(os.getenv("LLM_TIMEOUT_SECONDS", "180"))
LLM_MAX_RETRIES = int(os.getenv("LLM_MAX_RETRIES", "0"))
ENABLE_KNOWLEDGE_PROFILE_CONTEXT = (
    os.getenv("ENABLE_KNOWLEDGE_PROFILE_CONTEXT", "false").lower() == "true"
)
