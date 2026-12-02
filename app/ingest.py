from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

WORD_RE = re.compile(r"\S+")
HEADING_RE = re.compile(r"^##\s+(.+)$", re.MULTILINE)


@dataclass(frozen=True)
class Chunk:
    doc_id: str
    title: str
    heading: str
    chunk_index: int
    text: str

    @property
    def chunk_id(self) -> str:
        return f"{self.doc_id}#{self.chunk_index}"

    @property
    def retrieval_text(self) -> str:
        return f"{self.title}. {self.heading}. {self.text}"


@dataclass(frozen=True)
class Document:
    doc_id: str
    title: str
    path: str
    text: str


def _split_sections(text: str) -> list[tuple[str, str]]:
    """Split a markdown document into (heading, body) sections."""
    matches = list(HEADING_RE.finditer(text))
    if not matches:
        return [("Overview", text)]

    sections: list[tuple[str, str]] = []
    preamble = text[: matches[0].start()].strip()
    if preamble:
        sections.append(("Overview", preamble))

    for i, match in enumerate(matches):
        heading = match.group(1).strip()
        start = match.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        body = text[start:end].strip()
        if body:
            sections.append((heading, body))
    return sections


def _chunk_words(text: str, size: int, overlap: int) -> list[str]:
    words = WORD_RE.findall(text)
    if not words:
        return []
    if len(words) <= size:
        return [" ".join(words)]

    chunks: list[str] = []
    step = max(1, size - overlap)
    for start in range(0, len(words), step):
        window = words[start : start + size]
        if not window:
            break
        chunks.append(" ".join(window))
        if start + size >= len(words):
            break
    return chunks


def load_documents(corpus_dir: Path) -> list[Document]:
    documents: list[Document] = []
    for path in sorted(corpus_dir.glob("*.md")):
        text = path.read_text(encoding="utf-8").strip()
        title_match = re.search(r"^#\s+(.+)$", text, re.MULTILINE)
        title = title_match.group(1).strip() if title_match else path.stem.replace("_", " ").title()
        documents.append(
            Document(doc_id=path.stem, title=title, path=str(path), text=text)
        )
    return documents


def build_chunks(documents: list[Document], size: int = 110, overlap: int = 25) -> list[Chunk]:
    chunks: list[Chunk] = []
    for doc in documents:
        index = 0
        for heading, body in _split_sections(doc.text):
            for piece in _chunk_words(body, size=size, overlap=overlap):
                chunks.append(
                    Chunk(
                        doc_id=doc.doc_id,
                        title=doc.title,
                        heading=heading,
                        chunk_index=index,
                        text=piece,
                    )
                )
                index += 1
    return chunks
