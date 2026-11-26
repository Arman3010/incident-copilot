"""Runbook retrieval. TF-IDF by default; FAISS + Ollama embeddings optional."""
import glob
import hashlib
import json
import logging
import os
import re
from dataclasses import dataclass, field
from typing import Dict, List

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

from . import config

log = logging.getLogger(__name__)


@dataclass
class Runbook:
    id: str
    title: str
    severity: str
    sections: Dict[str, str] = field(default_factory=dict)

    def full_text(self) -> str:
        return "\n".join(f"## {k}\n{v}" for k, v in self.sections.items())


@dataclass
class Hit:
    runbook: Runbook
    score: float


def load_runbooks(directory: str) -> List[Runbook]:
    books = []
    for path in sorted(glob.glob(os.path.join(directory, "*.md"))):
        rid = os.path.splitext(os.path.basename(path))[0]
        raw = open(path, encoding="utf-8").read()
        title = (re.search(r"^#\s+(.+)$", raw, re.M) or [None, rid])[1].strip()
        sev = (re.search(r"^Severity:\s*(\w+)", raw, re.M | re.I) or [None, "medium"])[1].lower()
        book = Runbook(rid, title, sev)
        for part in re.split(r"^##\s+", raw, flags=re.M)[1:]:
            head, _, body = part.partition("\n")
            book.sections[head.strip()] = body.strip()
        books.append(book)
    return books


def _atomic_write_json(path: str, data: dict) -> None:
    directory = os.path.dirname(os.path.abspath(path))
    os.makedirs(directory, exist_ok=True)
    temp_path = f"{path}.{os.getpid()}.tmp"
    try:
        with open(temp_path, "w", encoding="utf-8") as handle:
            json.dump(data, handle, separators=(",", ":"))
        os.replace(temp_path, path)
    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)


def _load_cached_vectors(path: str) -> Dict[str, list]:
    try:
        with open(path, encoding="utf-8") as handle:
            payload = json.load(handle)
        return payload.get("vectors", {}) if payload.get("version") == 1 else {}
    except FileNotFoundError:
        return {}
    except (OSError, ValueError, TypeError) as exc:
        log.warning("Embedding cache %s could not be read (%s); rebuilding it", path, exc)
        return {}


def _faiss_vectors(docs: List[str], embed) -> np.ndarray:
    path = config.EMBEDDING_CACHE_PATH
    cached = _load_cached_vectors(path)
    active = {}
    vectors = []
    for doc in docs:
        fingerprint = hashlib.sha256(
            f"{config.OLLAMA_URL}\0{config.EMBED_MODEL}\0{doc}".encode("utf-8")
        ).hexdigest()
        vector = cached.get(fingerprint)
        if vector is None:
            vector = np.asarray(embed(doc), dtype="float32").tolist()
        vector = np.asarray(vector, dtype="float32")
        if vector.ndim != 1 or not vector.size:
            raise ValueError("Ollama returned an empty or invalid embedding vector")
        vectors.append(vector)
        active[fingerprint] = vector.tolist()

    dimensions = {vector.shape[0] for vector in vectors}
    if len(dimensions) != 1:
        raise ValueError(f"Embedding dimensions differ across runbook chunks: {sorted(dimensions)}")
    _atomic_write_json(path, {"version": 1, "vectors": active})
    return np.stack(vectors).astype("float32")


class Retriever:
    def __init__(self, directory: str, backend: str = "tfidf"):
        self.books = load_runbooks(directory)
        if not self.books:
            raise RuntimeError(f"No runbooks found in {directory}")
        # One chunk per (runbook, section); the best chunk score represents the runbook.
        self.chunks = [(b, f"{b.title}. {name}. {text}") for b in self.books for name, text in b.sections.items()]
        self.backend = backend
        docs = [c[1] for c in self.chunks]
        if backend == "faiss":
            import faiss
            from .llm import embed

            self._embed = embed
            self._faiss = faiss
            vecs = _faiss_vectors(docs, embed)
            faiss.normalize_L2(vecs)
            self.index = faiss.IndexFlatIP(vecs.shape[1])
            self.index.add(vecs)
        else:
            self.vec = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, stop_words="english")
            self.matrix = self.vec.fit_transform(docs)

    def _scores(self, query: str) -> np.ndarray:
        if self.backend == "faiss":
            q = np.array([self._embed(query)], dtype="float32")
            self._faiss.normalize_L2(q)
            scores, idx = self.index.search(q, len(self.chunks))
            out = np.zeros(len(self.chunks))
            out[idx[0]] = scores[0]
            return out
        q = self.vec.transform([query])
        return (self.matrix @ q.T).toarray().ravel()

    def search(self, query: str, k: int = 3) -> List[Hit]:
        scores = self._scores(query)
        best: Dict[str, Hit] = {}
        for (book, _), s in zip(self.chunks, scores):
            if book.id not in best or s > best[book.id].score:
                best[book.id] = Hit(book, float(s))
        return sorted(best.values(), key=lambda h: -h.score)[:k]
