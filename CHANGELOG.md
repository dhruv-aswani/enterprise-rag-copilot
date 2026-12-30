# Changelog

All notable changes to this project are documented here. The format follows Keep a Changelog, and the project uses semantic versioning.

## [Unreleased]

### Added

- Offline refusal study comparing five coverage thresholds on 13 answerable questions and six unsupported probes. See [the study](docs/REFUSAL_STUDY.md).

- Terminal walkthrough in `docs/DEMO.md` covering health, a grounded answer, a refusal, blank-question validation, and the eval.
- 30-second terminal demo GIF in `docs/demo.gif`, embedded in the README.

### Fixed

- `retrieved` now returns every ranked candidate, not only the chunks used in the answer. This restores the retrieval-versus-generation debugging signal described in `docs/CASE_STUDY.md`.
- Blank or whitespace-only questions are rejected with HTTP 422, and surrounding whitespace is trimmed from valid questions.

### Tests

- Added regression tests for the full `retrieved` list, whitespace-only rejection, and question trimming. 17 tests pass at 90% coverage.

## [0.1.0] - 2026-12-02

### Added

- Deterministic RAG service over a 10-document synthetic enterprise policy corpus.
- Section-aware markdown chunking with overlapping word windows.
- Dependency-free BM25 index with IDF-weighted query coverage.
- Refusal gate that returns no citations when coverage is below the threshold.
- Extractive answerer with inline chunk citations and earliest-near-best sentence selection.
- Optional OpenAI-compatible LLM mode with strict JSON output, citation validation, and deterministic fallback.
- FastAPI endpoints for health, documents, query, and the latest evaluation results.
- 15-case golden evaluation set covering answerable and unanswerable questions.
- Evaluation runner with pass rate, retrieval hit rate, citation precision, fact coverage, refusal accuracy, and latency percentiles.
- 14 tests, including mocked LLM guardrail tests.
- Dockerfile, docker-compose, Makefile, and GitHub Actions CI.
- Architecture, design decisions, limitations, roadmap, and a case study in the README and `docs/`.

### Results

- 15/15 golden cases pass.
- 100% retrieval hit rate, citation precision, fact coverage, and refusal accuracy.
- p95 retrieval latency 0.46 ms; mean 0.28 ms.

### Notes

- The corpus is synthetic. Results do not claim production accuracy on arbitrary enterprise documents.
- The evaluation set is small and exists to catch regressions, not to win a benchmark.
