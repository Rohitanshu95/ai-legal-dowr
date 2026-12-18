from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.config import DATA_DIR, LANGFUSE_ENABLED, init_langfuse
from app.database import init_db, list_cases
from app.lms_adapter import sync_local_cases
from routes import cases, chat, drafts, kpis


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_langfuse()
    init_db()
    sync_local_cases(force_ai=False)
    yield
    if LANGFUSE_ENABLED:
        from langfuse import get_client

        get_client().flush()


app = FastAPI(
    title="DoWR Odisha - AI Litigation Management Assistant",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve case PDFs for Screen 3 split-screen viewer
app.mount("/pdfs", StaticFiles(directory=str(DATA_DIR)), name="pdfs")

app.include_router(kpis.router)
app.include_router(cases.router)
app.include_router(chat.router)
app.include_router(drafts.router)


@app.get("/health")
def health():
    return {"status": "ok"}
