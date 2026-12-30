# Enterprise RAG Copilot

A FastAPI service that searches ten fictional company policies, cites the passages it uses and can decline questions with weak evidence.

[![ci](https://github.com/dhruv-aswani/enterprise-rag-copilot/actions/workflows/ci.yml/badge.svg)](https://github.com/dhruv-aswani/enterprise-rag-copilot/actions/workflows/ci.yml)
![release](https://img.shields.io/github/v/release/dhruv-aswani/enterprise-rag-copilot)
![python](https://img.shields.io/badge/python-3.11%2B-blue)
![license](https://img.shields.io/badge/license-MIT-green)

[Quickstart](#quickstart) · [API walkthrough](docs/DEMO.md) · [Architecture](#architecture) · [Refusal study](docs/REFUSAL_STUDY.md)

## When should a policy search service decline to answer?

Ask who can delete audit logs and the service returns the retention period. The passage is relevant, yet the policy never specifies deletion rights. The original 15 regression cases passed without detecting this failure.

I tested five coverage thresholds using six additional unsupported questions. Raising the threshold from 0.45 to 0.75 prevented three unsupported answers but lost eight previously correct ones. I kept the default and documented the [trade-off and reproduction steps](docs/REFUSAL_STUDY.md).

The default configuration runs offline against ten synthetic policies. No API key or client data is required.

![Terminal demo: a cited answer, a refusal, and a passing golden eval](docs/demo.gif)

## Evaluation at a glance

| Test set | Default (0.45) | Stricter (0.75) |
| --- | ---: | ---: |
| Answerable cases passing | 13/13 | 5/13 |
| Additional unsupported questions declined | 3/6 | 6/6 |

The original [regression suite](evals/golden.jsonl) also includes two unrelated questions, both declined at the default threshold. The six additional probes test questions with policy vocabulary. These small samples measure behavior on this corpus only.

## Architecture

```mermaid
flowchart LR
    A[Markdown corpus] --> B[Section-aware chunker]
    B --> C[BM25 index]
    Q[Question] --> C
    C --> D{IDF coverage above threshold?}
    D -- no --> E[Refusal, no citations]
    D -- yes --> F[Extractive answerer]
    D -- yes --> G[Optional LLM answerer]
    G --> H{JSON and citations valid?}
    H -- no --> F
    H -- yes --> I[Cited answer]
    F --> I
    I --> J[FastAPI response]
```

The refusal gate runs before generation. A query below the cutoff never reaches the model. A query above it can still ask for a fact missing from the retrieved passage.

## Quickstart

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open http://localhost:8000/docs for the interactive API.

```bash
curl -s http://localhost:8000/query \
  -H 'Content-Type: application/json' \
  -d '{"question": "How long are audit logs retained?"}' | python3 -m json.tool
```

```json
{
  "answer": "Audit logs are retained for 400 days in immutable object storage. [security_policy#4]",
  "refused": false,
  "citations": [
    {
      "doc_id": "security_policy",
      "title": "Information Security Policy",
      "chunk_id": "security_policy#4",
      "heading": "Audit logging",
      "score": 12.521,
      "snippet": "Audit logs are retained for 400 days in immutable object storage..."
    }
  ],
  "retrieved": [
    {"chunk_id": "security_policy#4", "score": 12.521}
  ],
  "mode": "extractive",
  "latency_ms": 0.4
}
```

The `retrieved` array is trimmed here for readability. The API returns the full citation object for every retrieved chunk.

Prefer a guided walkthrough? See [`docs/DEMO.md`](docs/DEMO.md) for a 30-second terminal transcript covering health, a grounded answer, a refusal, and the eval.

When the service declines a question, it returns no citations.

```json
{
  "answer": "I don't have enough information in the indexed documents to answer that...",
  "refused": true,
  "citations": [],
  "retrieved": [],
  "mode": "extractive",
  "latency_ms": 0.1
}
```

## Evaluation

```bash
python3 scripts/run_eval.py
```

The script writes `evals/results/latest.json` and `evals/results/latest.md`, prints a per-case table, and exits non-zero below the pass threshold.

Each case defines:

```json
{
  "id": "q01",
  "question": "How long are audit logs retained?",
  "expected_doc_ids": ["security_policy"],
  "expected_terms": ["400 days"],
  "should_refuse": false
}
```

A case passes when all of these hold:

1. The refusal decision matches `should_refuse`.
2. A gold document appears in the citations (answerable cases).
3. Every cited document is a gold document.
4. Every expected fact appears in the answer.

The suite includes two unanswerable questions. A system that always answers scores 0% refusal accuracy. A system that always refuses fails every answerable case.

## Optional LLM mode

The default mode is deterministic and needs no key. To use an OpenAI-compatible endpoint:

```bash
export RAG_MODE=llm
export LLM_API_KEY=sk-...
export LLM_MODEL=gpt-4o-mini
# export LLM_BASE_URL=https://api.openai.com/v1
uvicorn app.main:app --reload
```

The LLM is instructed to return strict JSON with `answer`, `citations`, and `refused`. The server then:

- drops individual citation IDs absent from the retrieved context,
- falls back to the extractive answer if no valid citation remains,
- preserves the retriever's refusal decision before the model is called.

CI does not call a live provider. The guardrail path is covered with mocked responses in `tests/test_llm_guardrails.py`.

## API

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/health` | Mode, document count, chunk count, version |
| `GET` | `/documents` | Indexed documents and chunk counts |
| `POST` | `/query` | Answer, citations, ranked passages and refusal status |
| `GET` | `/evals/latest` | Last eval run, if present |

## Design decisions

- **BM25 for a small corpus.** Lexical retrieval makes every match inspectable and keeps the baseline reproducible offline. It can miss paraphrases.
- **Separate retrieved passages from citations.** The API exposes both lists so a reviewer can distinguish a retrieval miss from a poor sentence choice. [See the rate-limit example](docs/CASE_STUDY.md).
- **Check citation IDs against retrieved passages.** Matching an ID establishes source identity. Whether the passage supports the answer requires separate evaluation.

## Verification

```bash
python -m pytest -q
python -m ruff check .
python scripts/run_eval.py --fail-under 0.85
python scripts/refusal_study.py
```

[CI](.github/workflows/ci.yml) runs lint, tests and the regression suite. The threshold study is a separate diagnostic. Model calls in tests use mocked responses.

## Deployment limits

The index is in memory. The API has no authentication, tenant isolation or rate limiting. Use synthetic documents for local evaluation. Optional LLM mode sends the question and retrieved text to the configured provider.

## License

[MIT](LICENSE) · [Dhruv Aswani](https://github.com/dhruv-aswani)
