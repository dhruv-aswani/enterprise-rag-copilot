from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
CORPUS_DIR = ROOT_DIR / "data" / "corpus"
EVAL_RESULTS_DIR = ROOT_DIR / "evals" / "results"


def _env_int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, str(default)))
    except ValueError:
        return default


def _env_float(name: str, default: float) -> float:
    try:
        return float(os.getenv(name, str(default)))
    except ValueError:
        return default


@dataclass(frozen=True)
class Settings:
    top_k: int = field(default_factory=lambda: _env_int("RAG_TOP_K", 4))
    refusal_threshold: float = field(
        default_factory=lambda: _env_float("RAG_REFUSAL_THRESHOLD", 0.45)
    )
    mode: str = field(default_factory=lambda: os.getenv("RAG_MODE", "extractive").lower())
    llm_base_url: str = field(
        default_factory=lambda: os.getenv("LLM_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    )
    llm_api_key: str = field(default_factory=lambda: os.getenv("LLM_API_KEY", ""))
    llm_model: str = field(default_factory=lambda: os.getenv("LLM_MODEL", "gpt-4o-mini"))
    llm_timeout_seconds: float = field(
        default_factory=lambda: _env_float("LLM_TIMEOUT_SECONDS", 30.0)
    )

    @property
    def llm_enabled(self) -> bool:
        return self.mode == "llm" and bool(self.llm_api_key)


settings = Settings()
