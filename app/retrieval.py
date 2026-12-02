from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass

from app.ingest import Chunk

TOKEN_RE = re.compile(r"[a-z0-9]+(?:[.%-][a-z0-9]+)*%?")

STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "do", "does", "for", "from",
    "how", "i", "if", "in", "is", "it", "its", "many", "much", "must", "of", "on",
    "or", "our", "should", "that", "the", "their", "there", "these", "this", "to",
    "was", "we", "what", "when", "where", "which", "who", "why", "will", "with",
}


def tokenize(text: str) -> list[str]:
    return [token for token in TOKEN_RE.findall(text.lower()) if token not in STOPWORDS]


@dataclass(frozen=True)
class SearchHit:
    chunk: Chunk
    score: float
    coverage: float


class BM25Index:
    """Small, dependency-free BM25 index with an IDF-weighted coverage signal.

    Coverage is used for refusal: a question that shares only common words with
    the corpus should be refused even if BM25 returns a weak top hit.
    """

    def __init__(self, chunks: list[Chunk], k1: float = 1.5, b: float = 0.75) -> None:
        if not chunks:
            raise ValueError("BM25Index requires at least one chunk")
        self.chunks = chunks
        self.k1 = k1
        self.b = b
        self._tokens = [tokenize(chunk.retrieval_text) for chunk in chunks]
        self._term_counts = [Counter(tokens) for tokens in self._tokens]
        self._doc_lengths = [len(tokens) for tokens in self._tokens]
        self._avg_length = sum(self._doc_lengths) / len(self._doc_lengths)

        document_frequency: Counter[str] = Counter()
        for counts in self._term_counts:
            document_frequency.update(counts.keys())
        total = len(chunks)
        self.idf = {
            term: math.log(1 + (total - frequency + 0.5) / (frequency + 0.5))
            for term, frequency in document_frequency.items()
        }
        self._unseen_idf = math.log(1 + (total - 0 + 0.5) / (0 + 0.5))

    def _term_idf(self, term: str) -> float:
        return self.idf.get(term, self._unseen_idf)

    def search(self, query: str, top_k: int = 4) -> list[SearchHit]:
        query_terms = tokenize(query)
        if not query_terms:
            return []

        query_idf_total = sum(self._term_idf(term) for term in set(query_terms)) or 1.0
        hits: list[SearchHit] = []

        for index, counts in enumerate(self._term_counts):
            score = 0.0
            for term in query_terms:
                frequency = counts.get(term, 0)
                if not frequency:
                    continue
                denominator = frequency + self.k1 * (
                    1 - self.b + self.b * self._doc_lengths[index] / self._avg_length
                )
                score += self._term_idf(term) * (frequency * (self.k1 + 1)) / denominator

            if score <= 0:
                continue

            matched_idf = sum(
                self._term_idf(term) for term in set(query_terms) if counts.get(term, 0) > 0
            )
            coverage = matched_idf / query_idf_total
            hits.append(SearchHit(chunk=self.chunks[index], score=score, coverage=coverage))

        hits.sort(key=lambda hit: (hit.score, hit.coverage), reverse=True)
        return hits[:top_k]
