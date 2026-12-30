# Enterprise RAG Copilot

Search ten synthetic company policies and inspect the evidence behind each answer. Built with FastAPI and BM25. The default service runs locally without an API key.

[![ci](https://github.com/dhruv-aswani/enterprise-rag-copilot/actions/workflows/ci.yml/badge.svg)](https://github.com/dhruv-aswani/enterprise-rag-copilot/actions/workflows/ci.yml)
[![release](https://img.shields.io/github/v/release/dhruv-aswani/enterprise-rag-copilot)](https://github.com/dhruv-aswani/enterprise-rag-copilot/releases/latest)
![python](https://img.shields.io/badge/python-3.11%2B-blue)
![license](https://img.shields.io/badge/license-MIT-green)

[Quickstart](#quickstart) · [API walkthrough](docs/DEMO.md) · [Architecture](#architecture) · [Refusal study](docs/REFUSAL_STUDY.md)

![Browser demo showing one cited passage among four retrieval candidates](docs/demo.png)

## When should a policy search service decline to answer?

Ask who can delete audit logs and the service returns the retention period. The passage is relevant, yet the policy never specifies deletion rights. The original 15 regression cases passed without detecting this failure.

I tested five coverage thresholds using six additional unsupported questions. Raising the threshold from 0.45 to 0.75 prevented three unsupported answers but lost eight previously correct ones. I kept the default and documented the [trade-off and reproduction steps](docs/REFUSAL_STUDY.md).

[Watch the original terminal walkthrough](docs/demo.gif) · [View the evaluation report](evals/results/latest.md)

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
    C --> D{Coverage meets threshold?}
    D -- no --> E[Refusal, no citations]
    D -- yes --> F[Extractive answerer]
    D -- yes --> G[Optional LLM answerer]
    G -- refuses --> E
    G -- answers --> H{JSON and citations valid?}
    H -- no --> F
    H -- yes --> I[Cited answer]
    F --> I
    I --> J[FastAPI response]
    E --> J
```

The refusal gate runs before generation. A query below the cutoff never reaches the model. A query above it can still ask for a fact missing from the retrieved passage.

## Quickstart

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open [the browser demo](http://localhost:8000/demo) or [the API docs](http://localhost:8000/docs). The demo uses the same query endpoint as the command below.

| Try this example | What to inspect |
| --- | --- |
| Audit log retention | Compare the cited passage with the three other candidates. |
| Weak evidence | The top passage mentions logs, but its coverage falls below 45%. The service declines to answer. |
| Known failure | A passage about retention clears the cutoff even though the question asks about deletion rights. |

Use the default extractive settings to reproduce these examples.

```bash
curl -s http://localhost:8000/query \
  -H 'Content-Type: application/json' \
  -d '{"question": "How long are audit logs retained?"}' | python3 -m json.tool
```

### Reading a response

- `retrieved` lists the ranked candidates, including on refusals. Each carries a BM25 score and IDF-weighted query coverage. Coverage measures overlap, not confidence.
- `citations` lists only passages used in the answer. Check `refused` before displaying the answer. On refusal, citations are empty even when retrieval found candidates.
- `decision` distinguishes `no_match`, `low_coverage`, `extractive`, `model_answer`, `model_refusal` and `extractive_fallback`. The `mode` field describes the configured service mode.
- `threshold` is the minimum coverage required before the answer step. A model can still refuse after retrieval passes.

## Evaluation

```bash
python3 scripts/run_eval.py
```

Pass `--json` for machine-readable stdout. The script writes `evals/results/latest.json` and `evals/results/latest.md`, prints a per-case table, and exits non-zero below the pass threshold.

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
2. An expected document appears among the retrieved passages for each answerable case.
3. Answerable cases cite at least one document, and every citation refers to an expected document. Refusals have no citations.
4. Every expected term appears in the answer. These substring checks do not establish semantic correctness.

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

- checks that every citation ID appears in the retrieved context,
- uses the extractive fallback for malformed output, missing citations or any unknown ID,
- preserves the retriever's refusal decision before the model is called.

CI does not call a live provider. The guardrail path is covered with mocked responses in `tests/test_llm_guardrails.py`.

## API

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/demo` | Interactive policy search and passage inspection |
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
python scripts/run_eval.py --fail-under 1.0
python scripts/refusal_study.py
```

[CI](.github/workflows/ci.yml) runs lint, tests and the regression suite. The threshold study is a separate diagnostic. Model calls in tests use mocked responses.

## Deployment limits

The index is in memory. The API has no authentication, tenant isolation or rate limiting. Use synthetic documents for local evaluation. Optional LLM mode sends the question and retrieved text to the configured provider.

## License

[MIT](LICENSE) · [Dhruv Aswani](https://github.com/dhruv-aswani)
