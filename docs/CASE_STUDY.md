# Case Study: Building a Citation-First RAG Service

## Context

Enterprise knowledge assistants fail in predictable ways. They answer questions that the corpus does not support. They cite a document that was never retrieved. They sound confident while being wrong. A demo can hide all three problems because the demo questions were chosen to work.

This project started from the opposite direction: define the failure modes first, then build a system that makes them visible.

Constraints:

- No API key required to run or evaluate the project.
- No vector database or external service for the baseline.
- Every answer must be traceable to a retrieved chunk.
- Refusal must be a valid outcome.
- A prompt or retrieval change must be measurable in CI.

The corpus is 10 synthetic policy documents for a fictional company. The questions are 15 labelled cases: 13 answerable and 2 unanswerable.

## Architecture

The pipeline has five stages:

1. **Ingest.** Markdown documents are split by `##` headings, then into 110-word windows with 25-word overlap. Keeping the heading with each chunk preserves local context.
2. **Retrieve.** A dependency-free BM25 index ranks chunks. A second signal, IDF-weighted query coverage, measures how much of the question the chunk actually contains.
3. **Gate.** If the best coverage is below 0.45, the service refuses. The model is never called.
4. **Answer.** The default path selects one or two extractive sentences and appends chunk ids. The optional LLM path receives only the retrieved chunks.
5. **Validate.** LLM citations must match retrieved chunk ids. The service drops unknown IDs and falls back to extraction when parsing fails or no valid citation remains.

The API returns both `citations` (used in the answer) and `retrieved` (ranked candidates). That distinction matters when debugging: a wrong answer with the right chunk retrieved is a generation problem, while a wrong answer with the wrong chunk retrieved is a retrieval problem.

## Evaluation design

A case passes only when four conditions hold:

- The refusal decision matches the label.
- A gold document is cited.
- Every cited document is a gold document.
- The expected fact appears in the answer.

Both original refusal cases have little vocabulary overlap with the policies. The [follow-up study](REFUSAL_STUDY.md) tests six harder questions. A system that always answers gets 13/15 and fails the refusal metric. A system that always refuses gets 2/15.

The eval runs in CI with `--fail-under 0.85`. Results are written to `evals/results/latest.json` and `latest.md`, so every run leaves an inspectable artifact.

## What broke, and what changed

### Failure 1: the right chunk, the wrong sentence

The first run scored 14/15. The failing case asked: "What is the API rate limit per tenant?"

The retriever found the correct chunk. The answerer returned:

> Rate limits are enforced per tenant, not per user, so one noisy integration can affect the whole account.

That sentence is true and relevant, but it does not contain the fact the user asked for. The next sentence in the same chunk did:

> The public API allows 600 requests per minute per tenant.

The sentence scorer had ranked the first sentence higher because it matched "rate," "limits," and "tenant" exactly, while the factual sentence matched "API" and "tenant" but not "rate limit."

The fix was to stop choosing the single highest-scoring sentence. For each candidate chunk, the answerer now chooses the earliest sentence within 60% of the best score in that chunk. Direct answers usually come before supporting detail. The case passed on the next run, and the rule generalized to the other quantity questions.

### Failure 2: over-citation

The next run scored 14/15 again, this time on: "How long is customer data retained after contract termination?"

The answer included the correct fact from `data_retention`, then added:

> Third-party access is removed within 24 hours of contract termination.

That sentence came from the security policy. It shared the phrase "contract termination," so its coverage score was just high enough to pass the refusal threshold. The answer was technically true but irrelevant, and it cited a non-gold document.

The fix was to require a second chunk to be nearly as relevant as the best chunk: coverage within 80% of the top hit and a BM25 score within 60%. A supporting chunk now has to earn its place. The case passed, and citation precision returned to 100%.

These two failures are the most useful part of the project. Both were invisible in a manual demo. Both were caught by a labelled case and fixed with a general rule, not a special case for one question.

## Final results

| Metric | Result |
| --- | --- |
| Pass rate | 100.0% (15/15) |
| Retrieval hit rate | 100.0% |
| Citation precision | 100.0% |
| Expected-fact coverage | 100.0% |
| Refusal accuracy | 100.0% |
| p95 retrieval latency | 0.46 ms |

The latency number is in-process BM25 over a tiny corpus. It is useful as a regression baseline, not as a production capacity claim.

## What this demonstrates

- Retrieval evaluation with labelled gold documents, not vibes.
- Refusal as a measured behaviour.
- Citation validation as a runtime guardrail, not a prompt instruction.
- A deterministic baseline that makes LLM changes comparable.
- CI that fails on quality regressions.
- The ability to diagnose whether a failure is retrieval or generation.

## What I would build next

1. Add embeddings and reciprocal rank fusion, then measure whether recall improves on paraphrased questions.
2. Add a reranker and compare nDCG@5 against the BM25 baseline.
3. Expand the golden set with multi-hop and adversarial questions before adding an agent layer.
4. Move the index to Postgres and pgvector for persistence and tenant isolation.
5. Add OpenTelemetry spans around retrieval, generation, and guardrail decisions.

The order matters. Retrieval quality comes before generation quality, and evaluation comes before both.
