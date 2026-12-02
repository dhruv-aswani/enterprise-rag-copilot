from __future__ import annotations

import json

from app.engine import RAGEngine


class FakeResponse:
    def __init__(self, payload: dict) -> None:
        self.payload = payload

    def raise_for_status(self) -> None:
        return None

    def json(self) -> dict:
        return {
            "choices": [
                {"message": {"content": json.dumps(self.payload)}},
            ]
        }


def test_llm_answer_accepts_valid_citation(engine: RAGEngine, monkeypatch) -> None:
    hits = engine.index.search("How long are audit logs retained?", top_k=2)
    chunk_id = hits[0].chunk.chunk_id
    payload = {
        "answer": "Audit logs are retained for 400 days.",
        "citations": [chunk_id],
        "refused": False,
    }
    monkeypatch.setattr("app.engine.httpx.post", lambda *args, **kwargs: FakeResponse(payload))

    result = engine._llm_answer("How long are audit logs retained?", hits)

    assert result is not None
    answer, used_hits, refused = result
    assert refused is False
    assert "400 days" in answer
    assert f"[{chunk_id}]" in answer
    assert [hit.chunk.chunk_id for hit in used_hits] == [chunk_id]


def test_llm_answer_rejects_unknown_citation(engine: RAGEngine, monkeypatch) -> None:
    hits = engine.index.search("How long are audit logs retained?", top_k=2)
    payload = {
        "answer": "Audit logs are retained for 400 days.",
        "citations": ["invented_doc#9"],
        "refused": False,
    }
    monkeypatch.setattr("app.engine.httpx.post", lambda *args, **kwargs: FakeResponse(payload))

    assert engine._llm_answer("How long are audit logs retained?", hits) is None


def test_llm_answer_honors_refusal(engine: RAGEngine, monkeypatch) -> None:
    hits = engine.index.search("How long are audit logs retained?", top_k=2)
    payload = {"answer": "", "citations": [], "refused": True}
    monkeypatch.setattr("app.engine.httpx.post", lambda *args, **kwargs: FakeResponse(payload))

    result = engine._llm_answer("How long are audit logs retained?", hits)

    assert result is not None
    answer, used_hits, refused = result
    assert refused is True
    assert "enough information" in answer
    assert used_hits == []
