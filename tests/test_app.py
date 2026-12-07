from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.engine import RAGEngine
from app.retrieval import BM25Index, tokenize


def test_corpus_loads(engine: RAGEngine) -> None:
    assert len(engine.documents) >= 9
    assert len(engine.chunks) > len(engine.documents)
    chunk_ids = [chunk.chunk_id for chunk in engine.chunks]
    assert len(chunk_ids) == len(set(chunk_ids))


def test_tokenizer_keeps_versions_and_percentages() -> None:
    tokens = tokenize("TLS 1.3 keeps 99.9% uptime")
    assert "99.9%" in tokens
    assert "1.3" in tokens


def test_retrieval_finds_security_policy(engine: RAGEngine) -> None:
    hits = engine.index.search("How long are audit logs retained?", top_k=3)
    assert hits
    assert hits[0].chunk.doc_id == "security_policy"
    assert hits[0].coverage >= 0.45


def test_answer_is_grounded_and_cited(engine: RAGEngine) -> None:
    result = engine.query("What is the monthly uptime SLA?")
    assert result["refused"] is False
    assert "99.9%" in result["answer"]
    assert result["citations"]
    assert all(citation["doc_id"] == "sla" for citation in result["citations"])
    assert f"[{result['citations'][0]['chunk_id']}]" in result["answer"]


def test_retrieved_lists_all_ranked_candidates(engine: RAGEngine) -> None:
    result = engine.query("How long are audit logs retained?", top_k=4)
    retrieved_ids = [citation["chunk_id"] for citation in result["retrieved"]]
    citation_ids = [citation["chunk_id"] for citation in result["citations"]]
    scores = [citation["score"] for citation in result["retrieved"]]

    assert len(retrieved_ids) > len(citation_ids)
    assert set(citation_ids) <= set(retrieved_ids)
    assert retrieved_ids[0] == "security_policy#4"
    assert scores == sorted(scores, reverse=True)


def test_unanswerable_question_is_refused(engine: RAGEngine) -> None:
    result = engine.query("What is the CEO's salary?")
    assert result["refused"] is True
    assert result["citations"] == []
    assert "enough information" in result["answer"]


def test_api_health(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["documents"] >= 9
    assert body["mode"] == "extractive"


def test_api_query(client: TestClient) -> None:
    response = client.post("/query", json={"question": "How long do idempotency keys remain valid?"})
    assert response.status_code == 200
    body = response.json()
    assert body["refused"] is False
    assert "24 hours" in body["answer"]
    assert body["citations"]
    assert body["latency_ms"] >= 0


def test_api_rejects_empty_question(client: TestClient) -> None:
    response = client.post("/query", json={"question": ""})
    assert response.status_code == 422


def test_api_rejects_whitespace_only_question(client: TestClient) -> None:
    response = client.post("/query", json={"question": "   "})
    assert response.status_code == 422


def test_api_trims_question_whitespace(client: TestClient) -> None:
    response = client.post(
        "/query", json={"question": "  How long are audit logs retained?  "}
    )
    assert response.status_code == 200
    body = response.json()
    assert body["refused"] is False
    assert "400 days" in body["answer"]


def test_api_lists_documents(client: TestClient) -> None:
    response = client.get("/documents")
    assert response.status_code == 200
    documents = response.json()
    assert len(documents) >= 9
    assert {"doc_id", "title", "chunks"} <= set(documents[0])


def test_bm25_requires_chunks() -> None:
    with pytest.raises(ValueError):
        BM25Index([])


def test_llm_json_parser_handles_fences() -> None:
    parsed = RAGEngine._parse_json('```json\n{"answer": "ok", "citations": [], "refused": false}\n```')
    assert parsed["answer"] == "ok"
