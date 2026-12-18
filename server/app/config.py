import os
from pathlib import Path
from dotenv import load_dotenv

SERVER_DIR = Path(__file__).resolve().parent.parent
BASE_DIR = SERVER_DIR.parent
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "litigation.db"
CHROMA_DIR = DATA_DIR / "chroma_db"
EXPORTS_DIR = DATA_DIR / "exports"

load_dotenv(SERVER_DIR / ".env")

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.8-flash").strip() or "gemini-3.8-flash"

LANGSMITH_API_KEY = os.getenv("LANGSMITH_API_KEY", "").strip()
LANGSMITH_PROJECT = os.getenv("LANGSMITH_PROJECT", "dowr-ai-litigation").strip() or "dowr-ai-litigation"
LANGSMITH_TRACING_ENABLED = (
    os.getenv("LANGSMITH_TRACING", "").strip().lower() in {"1", "true", "yes", "on"}
    and bool(LANGSMITH_API_KEY)
    and "your_langsmith_api_key" not in LANGSMITH_API_KEY
)
if LANGSMITH_TRACING_ENABLED:
    os.environ.setdefault("LANGSMITH_PROJECT", LANGSMITH_PROJECT)
else:
    # Disable tracing when API key is missing/placeholder so requests don't emit auth errors
    os.environ["LANGSMITH_TRACING"] = "false"

LANGFUSE_PUBLIC_KEY = os.getenv("LANGFUSE_PUBLIC_KEY", "").strip()
LANGFUSE_SECRET_KEY = os.getenv("LANGFUSE_SECRET_KEY", "").strip()
LANGFUSE_BASE_URL = os.getenv("LANGFUSE_BASE_URL", "").strip()
LANGFUSE_ENABLED = bool(LANGFUSE_PUBLIC_KEY and LANGFUSE_SECRET_KEY)

_langfuse_initialized = False


def init_langfuse() -> None:
    """Initialize Langfuse client and instrument Google GenAI SDK once."""
    global _langfuse_initialized
    if _langfuse_initialized or not LANGFUSE_ENABLED:
        return
    from langfuse import get_client
    from openinference.instrumentation.google_genai import GoogleGenAIInstrumentor

    get_client()
    instrumentor = GoogleGenAIInstrumentor()
    if not instrumentor.is_instrumented_by_opentelemetry:
        instrumentor.instrument()
    _langfuse_initialized = True

DATA_DIR.mkdir(parents=True, exist_ok=True)
CHROMA_DIR.mkdir(parents=True, exist_ok=True)
EXPORTS_DIR.mkdir(parents=True, exist_ok=True)
