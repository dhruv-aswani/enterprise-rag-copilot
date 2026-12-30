import json
from types import SimpleNamespace

import pytest

from app.config import Settings
from app.engine import RAGEngine
from scripts.run_eval import evaluate_case

QUESTION = "How long are audit logs retained?"


def test_demo_and_api(client):
    assert client.get("/").json()["demo"] == "/demo"
    demo = client.get("/demo")
    assert demo.headers["content-type"].startswith("text/html")
    assert "Known failure" in demo.text
    query = client.post("/query", json={"question": QUESTION}).json()
    assert query["decision"] == "extractive"
    assert query["retrieved"][0]["coverage"] >= query["threshold"]


@pytest.mark.parametrize(
    "question, decision",
    [
        ("How long are payroll logs retained?", "low_coverage"),
        ("zzzzzzzzzz", "no_match"),
    ],
)
def test_refusal_preserves_only_candidates(client, question, decision):
    result = client.post("/query", json={"question": question}).json()
    assert result["refused"] and not result["citations"]
    assert result["decision"] == decision
    assert bool(result["retrieved"]) == (decision == "low_coverage")
    assert all(hit["coverage"] < result["threshold"] for hit in result["retrieved"])


@pytest.mark.parametrize(
    "content, decision",
    [
        (None, "extractive_fallback"),
        ("invalid JSON", "extractive_fallback"),
        (
            {"answer": None, "refused": False, "citations": ["security_policy#4"]},
            "extractive_fallback",
        ),
        (
            {"answer": "ok", "refused": "false", "citations": ["security_policy#4"]},
            "extractive_fallback",
        ),
        (
            {"answer": "ok", "refused": False, "citations": ["security_policy#4", "bad"]},
            "extractive_fallback",
        ),
        (
            {"answer": "ok", "refused": False, "citations": ["security_policy#4", None]},
            "extractive_fallback",
        ),
        (
            {"answer": "400 days", "refused": False, "citations": ["security_policy#4"]},
            "model_answer",
        ),
        ({"answer": "", "refused": True, "citations": []}, "model_refusal"),
    ],
)
def test_model_path(monkeypatch, content, decision):
    engine = RAGEngine(config=Settings(mode="llm", llm_api_key="test", llm_model="test"))
    text = json.dumps(content) if isinstance(content, dict) else content
    response = SimpleNamespace(
        raise_for_status=lambda: None,
        json=lambda: {"choices": [{"message": {"content": text}}]},
    )
    monkeypatch.setattr("app.engine.httpx.post", lambda *a, **kw: response)
    result = engine.query(QUESTION)
    assert result["decision"] == decision
    assert result["retrieved"]
    if decision == "model_refusal":
        assert result["refused"] and not result["citations"]
    else:
        assert "400 days" in result["answer"]
        assert result["citations"][0]["chunk_id"] == "security_policy#4"


def test_retrieval_hit_is_independent_of_citation(engine, monkeypatch):
    result = engine.query(QUESTION)
    result["citations"] = [result["retrieved"][1]]
    monkeypatch.setattr(engine, "query", lambda _: result)
    case = dict(
        id="example", question=QUESTION, expected_doc_ids=["security_policy"], should_refuse=False
    )
    row = evaluate_case(engine, case)
    assert row["retrieval_hit"]
    assert not row["passed"]
    assert row["citation_precision"] == 0
    assert row["reasons"] == ["cited a non-gold document"]
