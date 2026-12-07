# Enterprise RAG Copilot

Enterprise policy RAG that cites every answer, refuses when evidence is weak, and proves quality with a 15-case golden eval suite in CI.

[![ci](https://github.com/dhruv-aswani/enterprise-rag-copilot/actions/workflows/ci.yml/badge.svg)](https://github.com/dhruv-aswani/enterprise-rag-copilot/actions/workflows/ci.yml)
![release](https://img.shields.io/github/v/release/dhruv-aswani/enterprise-rag-copilot)
![python](https://img.shields.io/badge/python-3.11%2B-blue)
![license](https://img.shields.io/badge/license-MIT-green)

Most RAG demos stop at "the model answered." Enterprise buyers ask harder questions: Does it cite the source? Does it refuse when the answer is not in the corpus? Did last week's prompt change make anything worse? How fast is retrieval?

This project treats those as first-class requirements. It ships a deterministic, zero-API-key RAG service, a 15-case golden evaluation set, citation validation, a refusal path, tests, Docker, and CI.

> This is an independent portfolio project built on a synthetic corpus for a fictional company. It is not EY client work and contains no client data.

**Terminal demo:** a cited answer, a refusal when the evidence is weak, and the golden eval.

![Terminal demo: a cited answer, a refusal, and a passing golden eval](docs/demo.gif)

## Results

Latest local run on 2026-12-02 (`python scripts/run_eval.py`):

| Metric | Result |
| --- | --- |
| Golden cases | 15 (13 answerable, 2 unanswerable) |
| Pass rate | 100.0% (15/15) |
| Retrieval hit rate | 100.0% |
| Citation precision | 100.0% |
| Expected-fact coverage | 100.0% |
| Refusal accuracy | 100.0% |
| p95 retrieval latency | 0.46 ms |
| Mean retrieval latency | 0.28 ms |

These numbers describe a small synthetic corpus and a deterministic extractive answerer. They are not a claim about production accuracy on arbitrary enterprise documents. The eval exists to catch regressions, not to win a benchmark.

## What it does

- Ingests 10 markdown policy documents from `data/corpus/`.
- Splits them by heading, then into overlapping word windows.
- Ranks chunks with a dependency-free BM25 index.
- Refuses when IDF-weighted query coverage is below a threshold, instead of guessing.
- Returns an extractive answer with inline chunk citations by default.
- Optionally calls any OpenAI-compatible chat endpoint and validates every returned citation against the retrieved chunks.
- Falls back to the extractive answerer if the LLM returns invalid JSON, an unknown citation, or no citation.
- Exposes the answer, citations, retrieved chunks, refusal flag, mode, and latency through FastAPI.
- Runs 15 golden cases in CI and fails the build below 85% pass rate.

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
    H -- yes --> I[Grounded answer]
    F --> I
    I --> J[FastAPI response]
```

The refusal gate runs before generation. A model cannot hallucinate its way past a question the retriever did not support.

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

Unanswerable questions are refused with no citations:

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

- rejects citations that were not in the retrieved context,
- falls back to the extractive answer if no valid citation remains,
- preserves the retriever's refusal decision before the model is called.

CI does not call a live provider. The guardrail path is covered with mocked responses in `tests/test_llm_guardrails.py`.

## API

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/health` | Mode, document count, chunk count, version |
| `GET` | `/documents` | Indexed documents and chunk counts |
| `POST` | `/query` | Grounded answer with citations |
| `GET` | `/evals/latest` | Last eval run, if present |

## Design decisions

**Refusal is a feature, not an error.** The retriever computes IDF-weighted coverage over the query terms. If the best chunk does not cover enough of the question, the service refuses before any generation. This is cheap, explainable, and catches out-of-corpus questions that BM25 would otherwise answer with a weak hit.

**Citations are validated, not trusted.** In LLM mode, a citation must match a chunk id that was actually retrieved. An answer with an invented source is discarded and replaced by the extractive path.

**BM25 before vectors.** The corpus is small and lexical. BM25 is deterministic, has no infrastructure cost, and makes retrieval failures easy to inspect. Adding embeddings without an eval set would make the system harder to debug, not better. Hybrid retrieval is the next step, behind the same eval.

**The extractive mode is the baseline.** It is not a fallback bolted on for demos. It gives the project a reproducible floor: every LLM change can be compared against a system that cannot hallucinate facts, only cite the wrong sentence.

**Sentence selection prefers the earliest near-best sentence.** Direct answers usually appear before supporting detail. The first version picked the highest-scoring sentence and returned "Rate limits are enforced per tenant" instead of "600 requests per minute." The eval caught it. See `docs/CASE_STUDY.md`.

## Project layout

```text
app/
  config.py        environment settings
  ingest.py        markdown parsing and chunking
  retrieval.py     BM25 index and coverage signal
  engine.py        refusal, extractive answers, LLM guardrails
  main.py          FastAPI routes
  schemas.py       request and response models
data/corpus/       10 synthetic policy documents
evals/
  golden.jsonl     15 labelled cases
  results/         latest JSON and markdown reports
scripts/run_eval.py
tests/             17 tests, including mocked LLM guardrails
docs/CASE_STUDY.md
docs/DEMO.md      terminal walkthrough
docs/demo.gif     recorded terminal demo
CHANGELOG.md
```

## Tests

```bash
pytest --cov=app --cov-report=term-missing
ruff check .
```

Coverage is 90% after the guardrail tests. The untested path is a live provider call, which is intentionally excluded from CI.

## Limitations

- The corpus is synthetic and small. Results do not transfer automatically to real documents.
- BM25 is lexical. It misses synonyms and paraphrases that embeddings would catch.
- The extractive answerer is terse. It returns one or two cited sentences, not a synthesized paragraph.
- The refusal threshold is tuned to this corpus. A production system would calibrate it per domain with labelled data.
- The demo has no authentication, tenant isolation, rate limiting, or persistent index. Those are deployment concerns, not solved here.
- Latency measures in-process retrieval only. It excludes network, LLM, and cold-start time.

## Roadmap

1. Hybrid retrieval: BM25 plus embeddings, fused with reciprocal rank fusion.
2. Reranker over the top 20 candidates, measured against the same golden set.
3. PDF and HTML ingestion with structure preservation.
4. Postgres and pgvector for a persistent, multi-tenant index.
5. Streaming answers with citation highlighting in a small web UI.
6. OpenTelemetry traces for retrieval, generation, and guardrail decisions.
7. A larger eval set with adversarial and multi-hop questions.

## License

MIT. See `LICENSE`.

## Author

Dhruv Aswani

- GitHub: [github.com/dhruv-aswani](https://github.com/dhruv-aswani)
- LinkedIn: [linkedin.com/in/dhruvaswani](https://www.linkedin.com/in/dhruvaswani)
- Email: [dhruvaswani4@gmail.com](mailto:dhruvaswani4@gmail.com)
