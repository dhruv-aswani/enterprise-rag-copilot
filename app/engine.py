from __future__ import annotations

import json
import re
import time
from pathlib import Path

import httpx

from app.config import CORPUS_DIR, Settings, settings
from app.ingest import Chunk, Document, build_chunks, load_documents
from app.retrieval import BM25Index, SearchHit, tokenize

SENTENCE_RE = re.compile(r"(?<=[.!?])\s+")
REFUSAL_MESSAGE = (
    "I don't have enough information in the indexed documents to answer that. "
    "Try asking about security, data retention, incidents, the API, SLAs, onboarding, "
    "deployment, support, or procurement."
)


class RAGEngine:
    def __init__(
        self,
        corpus_dir: Path = CORPUS_DIR,
        config: Settings = settings,
    ) -> None:
        self.settings = config
        self.documents: list[Document] = load_documents(corpus_dir)
        if not self.documents:
            raise RuntimeError(f"No markdown documents found in {corpus_dir}")
        self.chunks: list[Chunk] = build_chunks(self.documents)
        self.index = BM25Index(self.chunks)
        self._by_id = {chunk.chunk_id: chunk for chunk in self.chunks}

    @property
    def mode(self) -> str:
        return "llm" if self.settings.llm_enabled else "extractive"

    def document_summaries(self) -> list[dict[str, str | int]]:
        counts: dict[str, int] = {}
        for chunk in self.chunks:
            counts[chunk.doc_id] = counts.get(chunk.doc_id, 0) + 1
        return [
            {
                "doc_id": doc.doc_id,
                "title": doc.title,
                "chunks": counts.get(doc.doc_id, 0),
            }
            for doc in self.documents
        ]

    def query(self, question: str, top_k: int | None = None) -> dict:
        started = time.perf_counter()
        k = top_k or self.settings.top_k
        hits = self.index.search(question, top_k=k)
        best_coverage = max((hit.coverage for hit in hits), default=0.0)

        if not hits or best_coverage < self.settings.refusal_threshold:
            return self._response(
                answer=REFUSAL_MESSAGE,
                refused=True,
                citations=[],
                hits=hits,
                decision="low_coverage" if hits else "no_match",
                started=started,
            )

        if self.settings.llm_enabled:
            llm_result = self._llm_answer(question, hits)
            if llm_result is not None:
                answer, citation_hits, refused = llm_result
                return self._response(
                    answer=answer,
                    refused=refused,
                    citations=[] if refused else citation_hits,
                    hits=hits,
                    decision="model_refusal" if refused else "model_answer",
                    started=started,
                )

        answer, used_hits = self._extractive_answer(question, hits)
        return self._response(
            answer=answer,
            refused=False,
            citations=used_hits,
            hits=hits,
            decision="extractive_fallback" if self.settings.llm_enabled else "extractive",
            started=started,
        )

    def _response(
        self,
        answer: str,
        refused: bool,
        citations: list[SearchHit],
        hits: list[SearchHit],
        started: float,
        decision: str,
    ) -> dict:
        return {
            "answer": answer,
            "refused": refused,
            "decision": decision,
            "threshold": self.settings.refusal_threshold,
            "citations": [self._citation(hit) for hit in citations],
            "retrieved": [self._citation(hit) for hit in hits],
            "mode": self.mode,
            "latency_ms": round((time.perf_counter() - started) * 1000, 2),
        }

    @staticmethod
    def _citation(hit: SearchHit) -> dict:
        chunk = hit.chunk
        snippet = chunk.text if len(chunk.text) <= 240 else chunk.text[:237].rstrip() + "..."
        return {
            "doc_id": chunk.doc_id,
            "title": chunk.title,
            "chunk_id": chunk.chunk_id,
            "heading": chunk.heading,
            "score": round(hit.score, 3),
            "coverage": hit.coverage,
            "snippet": snippet,
        }

    def _extractive_answer(
        self, question: str, hits: list[SearchHit]
    ) -> tuple[str, list[SearchHit]]:
        query_terms = set(tokenize(question))
        threshold = max(self.settings.refusal_threshold, 0.35)
        best_coverage = max(hit.coverage for hit in hits)
        candidates = [
            hit
            for hit in hits
            if hit.coverage >= max(threshold, best_coverage * 0.8)
            and hit.score >= hits[0].score * 0.6
        ][:2] or hits[:1]

        scored: list[tuple[float, int, str, SearchHit]] = []
        for rank, hit in enumerate(candidates):
            for sentence in SENTENCE_RE.split(hit.chunk.text):
                sentence = sentence.strip().lstrip("-*").strip()
                if len(sentence) < 20:
                    continue
                terms = set(tokenize(sentence))
                matched = sum(self.index._term_idf(term) for term in query_terms & terms)
                if matched <= 0:
                    continue
                length_penalty = 1 + 0.015 * max(0, len(terms) - 40)
                scored.append((matched / length_penalty, rank, sentence, hit))

        if not scored:
            fallback = candidates[0]
            return self._with_markers([fallback.chunk.text[:320]], [fallback])

        # Prefer the earliest sentence that is close to the best match in its
        # chunk. Direct answers usually appear before supporting detail.
        selected: list[tuple[str, SearchHit]] = []
        seen_chunks: set[str] = set()
        for hit in candidates:
            sentences = [
                (score, sentence)
                for score, _rank, sentence, candidate_hit in scored
                if candidate_hit.chunk.chunk_id == hit.chunk.chunk_id
            ]
            if not sentences:
                continue
            best_score = max(score for score, _sentence in sentences)
            chosen = next(
                (sentence for score, sentence in sentences if score >= best_score * 0.6),
                sentences[0][1],
            )
            if hit.chunk.chunk_id in seen_chunks:
                continue
            selected.append((chosen, hit))
            seen_chunks.add(hit.chunk.chunk_id)
            if len(selected) == 2:
                break

        sentences = [sentence for sentence, _hit in selected]
        used_hits = [hit for _sentence, hit in selected]
        return self._with_markers(sentences, used_hits)

    @staticmethod
    def _with_markers(sentences: list[str], hits: list[SearchHit]) -> tuple[str, list[SearchHit]]:
        parts = [
            f"{sentence.rstrip()} [{hit.chunk.chunk_id}]"
            for sentence, hit in zip(sentences, hits, strict=False)
        ]
        return " ".join(parts), hits

    def _llm_answer(
        self, question: str, hits: list[SearchHit]
    ) -> tuple[str, list[SearchHit], bool] | None:
        context = "\n\n".join(
            f"[{hit.chunk.chunk_id}] {hit.chunk.title} > {hit.chunk.heading}\n{hit.chunk.text}"
            for hit in hits
        )
        system = (
            "You are an enterprise support assistant. Answer only from the supplied context. "
            "If the context does not contain the answer, set refused to true and leave citations empty. "
            'Return strict JSON only: {"answer": string, "citations": [string], "refused": boolean}. '
            "Every citation must be an exact chunk id from the context. Never invent chunk ids."
        )
        payload = {
            "model": self.settings.llm_model,
            "temperature": 0,
            "messages": [
                {"role": "system", "content": system},
                {
                    "role": "user",
                    "content": f"Question: {question}\n\nContext:\n{context}",
                },
            ],
        }
        try:
            response = httpx.post(
                f"{self.settings.llm_base_url}/chat/completions",
                headers={"Authorization": f"Bearer {self.settings.llm_api_key}"},
                json=payload,
                timeout=self.settings.llm_timeout_seconds,
            )
            response.raise_for_status()
            content = response.json()["choices"][0]["message"]["content"]
            if not isinstance(content, str):
                return None
            parsed = self._parse_json(content)
        except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError):
            return None

        if not isinstance(parsed, dict):
            return None

        refused = parsed.get("refused")
        if not isinstance(refused, bool):
            return None
        if refused:
            return REFUSAL_MESSAGE, [], True

        if not isinstance(parsed.get("answer"), str):
            return None
        answer = parsed["answer"].strip()
        raw_citations = parsed.get("citations", [])
        if not answer or not isinstance(raw_citations, list):
            return None

        valid_hits: list[SearchHit] = []
        seen: set[str] = set()
        for raw in raw_citations:
            if not isinstance(raw, str):
                return None
            chunk_id = raw.strip()
            if chunk_id in seen:
                continue
            hit = next((candidate for candidate in hits if candidate.chunk.chunk_id == chunk_id), None)
            if hit is None:
                return None
            valid_hits.append(hit)
            seen.add(chunk_id)

        # Guardrail: an answer with no valid citation is treated as ungrounded.
        if not valid_hits:
            return None

        markers = " ".join(f"[{hit.chunk.chunk_id}]" for hit in valid_hits)
        return f"{answer} {markers}", valid_hits, False

    @staticmethod
    def _parse_json(content: str) -> dict:
        content = content.strip()
        if content.startswith("```"):
            content = re.sub(r"^```(?:json)?\s*", "", content)
            content = re.sub(r"\s*```$", "", content)
        start = content.find("{")
        end = content.rfind("}")
        if start == -1 or end == -1 or end <= start:
            raise ValueError("No JSON object found")
        return json.loads(content[start : end + 1])
