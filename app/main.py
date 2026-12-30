from __future__ import annotations

import json
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse

from app import __version__
from app.config import EVAL_RESULTS_DIR
from app.engine import RAGEngine
from app.schemas import (
    DocumentSummary,
    HealthResponse,
    QueryRequest,
    QueryResponse,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.engine = RAGEngine()
    yield


app = FastAPI(
    title="Enterprise RAG Copilot",
    description=(
        "Citation-first retrieval over a synthetic enterprise policy corpus. "
        "Extractive mode runs with no API key; LLM mode is optional."
    ),
    version=__version__,
    lifespan=lifespan,
)


def get_engine(request: Request) -> RAGEngine:
    return request.app.state.engine


@app.get("/", include_in_schema=False)
def root() -> dict[str, str]:
    return {
        "service": "enterprise-rag-copilot",
        "version": __version__,
        "docs": "/docs",
        "demo": "/demo",
        "health": "/health",
    }


@app.get("/demo", include_in_schema=False)
def demo() -> FileResponse:
    return FileResponse(Path(__file__).with_name("demo.html"))


@app.get("/health", response_model=HealthResponse)
def health(request: Request) -> HealthResponse:
    engine = get_engine(request)
    return HealthResponse(
        status="ok",
        mode=engine.mode,
        documents=len(engine.documents),
        chunks=len(engine.chunks),
        version=__version__,
    )


@app.get("/documents", response_model=list[DocumentSummary])
def documents(request: Request) -> list[DocumentSummary]:
    return [DocumentSummary(**item) for item in get_engine(request).document_summaries()]


@app.post("/query", response_model=QueryResponse)
def query(payload: QueryRequest, request: Request) -> QueryResponse:
    result = get_engine(request).query(payload.question, top_k=payload.top_k)
    return QueryResponse(**result)


@app.get("/evals/latest")
def latest_eval() -> dict:
    path: Path = EVAL_RESULTS_DIR / "latest.json"
    if not path.exists():
        raise HTTPException(status_code=404, detail="No eval results yet. Run python scripts/run_eval.py")
    return json.loads(path.read_text(encoding="utf-8"))
