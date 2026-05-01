from __future__ import annotations

import math
import re
from collections import Counter
from pathlib import Path

from .models import InputDocument, RetrievedChunk, safe_read_text

DEFAULT_EXTENSIONS = {".md", ".txt", ".py", ".ts", ".tsx", ".js", ".java", ".go", ".sql", ".yaml", ".yml", ".json"}
TOKEN_RE = re.compile(r"[A-Za-z0-9_\-/.]+|[\u4e00-\u9fff]+")


def tokenize(text: str) -> list[str]:
    return [m.group(0).lower() for m in TOKEN_RE.finditer(text)]


def chunk_text(text: str, *, chunk_size: int = 1800, overlap: int = 200) -> list[str]:
    if len(text) <= chunk_size:
        return [text]
    chunks: list[str] = []
    start = 0
    while start < len(text):
        end = min(len(text), start + chunk_size)
        chunks.append(text[start:end])
        if end == len(text):
            break
        start = max(0, end - overlap)
    return chunks


class LocalRetriever:
    """Small dependency-free BM25-ish retriever for docs and code chunks."""

    def __init__(self) -> None:
        self.chunks: list[RetrievedChunk] = []
        self.term_freqs: list[Counter[str]] = []
        self.doc_freq: Counter[str] = Counter()
        self.avg_len: float = 1.0

    def add_documents(self, documents: list[InputDocument]) -> None:
        for doc in documents:
            for idx, chunk in enumerate(chunk_text(doc.content)):
                self.chunks.append(
                    RetrievedChunk(
                        source=doc.path,
                        kind=doc.kind,
                        chunk_id=f"{doc.path}:{idx}",
                        score=0.0,
                        content=chunk,
                    )
                )
        self._rebuild_index()

    def ingest_paths(self, paths: list[str], *, kind: str = "document") -> list[InputDocument]:
        docs: list[InputDocument] = []
        for raw in paths:
            path = Path(raw)
            if path.is_file():
                docs.append(InputDocument(path=str(path), kind=kind, content=safe_read_text(path)))
            elif path.is_dir():
                for file_path in path.rglob("*"):
                    if self._should_index(file_path):
                        file_kind = "code" if kind == "repo" else kind
                        docs.append(InputDocument(path=str(file_path), kind=file_kind, content=safe_read_text(file_path, max_chars=80_000)))
        self.add_documents(docs)
        return docs

    def search(self, query: str, *, top_k: int = 8) -> list[RetrievedChunk]:
        terms = tokenize(query)
        if not terms or not self.chunks:
            return []
        scored: list[RetrievedChunk] = []
        n_docs = len(self.chunks)
        k1 = 1.5
        b = 0.75
        for idx, chunk in enumerate(self.chunks):
            tf = self.term_freqs[idx]
            doc_len = sum(tf.values()) or 1
            score = 0.0
            for term in terms:
                if term not in tf:
                    continue
                df = self.doc_freq[term]
                idf = math.log(1 + (n_docs - df + 0.5) / (df + 0.5))
                denom = tf[term] + k1 * (1 - b + b * doc_len / self.avg_len)
                score += idf * (tf[term] * (k1 + 1)) / denom
            if score > 0:
                scored.append(chunk.model_copy(update={"score": round(score, 4)}))
        scored.sort(key=lambda c: c.score, reverse=True)
        return scored[:top_k]

    def _rebuild_index(self) -> None:
        self.term_freqs = []
        self.doc_freq = Counter()
        total_len = 0
        for chunk in self.chunks:
            tf = Counter(tokenize(chunk.content))
            self.term_freqs.append(tf)
            total_len += sum(tf.values())
            for term in tf:
                self.doc_freq[term] += 1
        self.avg_len = max(1.0, total_len / max(1, len(self.term_freqs)))

    @staticmethod
    def _should_index(path: Path) -> bool:
        if not path.is_file() or path.name.startswith("."):
            return False
        ignored = {".git", "node_modules", "dist", "build", "__pycache__", ".venv"}
        if any(part in ignored for part in path.parts):
            return False
        return path.suffix.lower() in DEFAULT_EXTENSIONS


def format_chunks(chunks: list[RetrievedChunk], *, max_chars: int = 12_000) -> str:
    parts: list[str] = []
    used = 0
    for chunk in chunks:
        header = f"\n--- source={chunk.source} kind={chunk.kind} score={chunk.score} ---\n"
        block = header + chunk.content.strip() + "\n"
        if used + len(block) > max_chars:
            remaining = max_chars - used
            if remaining > 200:
                parts.append(block[:remaining] + "\n...[context truncated]\n")
            break
        parts.append(block)
        used += len(block)
    return "".join(parts)
