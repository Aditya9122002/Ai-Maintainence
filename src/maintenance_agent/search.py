"""Document search: vector, keyword (BM25), and both combined with rank fusion."""

import json
import math
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

import httpx
import numpy as np


@dataclass(frozen=True)
class Chunk:
    source: str
    text: str


def split(text: str, size: int = 200, overlap: int = 40) -> list[str]:
    """Split into word windows. The overlap keeps a sentence on a border whole in one chunk."""
    if not 0 <= overlap < size:
        raise ValueError("overlap must be at least 0 and smaller than size")
    words = text.split()
    last_start = max(len(words) - overlap, 1)
    return [" ".join(words[i : i + size]) for i in range(0, last_start, size - overlap) if words]


def manual_chunks(folder: Path) -> list[Chunk]:
    chunks = []
    for path in sorted(folder.glob("*.jsonl")):
        for line in path.read_text(encoding="utf-8").splitlines():
            page = json.loads(line)
            source = f"{page['doc']} p.{page['page']}"
            chunks += [Chunk(source, part) for part in split(page["text"])]
    return chunks


def embed(texts: list[str], kind: str, url: str = "http://localhost:11434") -> np.ndarray:
    """nomic-embed-text needs a prefix saying whether the text is a document or a query."""
    body = {"model": "nomic-embed-text", "input": [f"search_{kind}: {t}" for t in texts]}
    response = httpx.post(f"{url}/api/embed", json=body, timeout=120)
    response.raise_for_status()
    vectors = np.array(response.json()["embeddings"], dtype=np.float32)
    return vectors / np.linalg.norm(vectors, axis=1, keepdims=True)


def _words(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


class KeywordIndex:
    """BM25: rare words count more, repeats count less each time, long chunks are penalised."""

    def __init__(self, texts: list[str], k1: float = 1.5, b: float = 0.75):
        self.k1, self.b = k1, b
        self.counts = [Counter(_words(t)) for t in texts]
        self.lengths = [sum(c.values()) for c in self.counts]
        self.average = sum(self.lengths) / max(len(self.lengths), 1)
        self.document_frequency = Counter(word for c in self.counts for word in c)

    def scores(self, query: str) -> np.ndarray:
        result = np.zeros(len(self.counts))
        for word in set(_words(query)):
            n = self.document_frequency[word]
            if not n:
                continue
            idf = math.log(1 + (len(self.counts) - n + 0.5) / (n + 0.5))
            for i, counts in enumerate(self.counts):
                if f := counts[word]:
                    norm = self.k1 * (1 - self.b + self.b * self.lengths[i] / self.average)
                    result[i] += idf * f * (self.k1 + 1) / (f + norm)
        return result


def fuse(rankings: list[list[int]], k: int = 60) -> list[int]:
    """Reciprocal rank fusion: each list gives 1/(k + rank). Uses ranks, not raw scores."""
    scores: Counter[int] = Counter()
    for ranking in rankings:
        for rank, item in enumerate(ranking, 1):
            scores[item] += 1 / (k + rank)
    return [item for item, _ in sorted(scores.items(), key=lambda pair: (-pair[1], pair[0]))]


class SearchIndex:
    def __init__(self, chunks: list[Chunk], vectors: np.ndarray, embed_query=None):
        if len(chunks) != len(vectors):
            raise ValueError("every chunk needs exactly one vector")
        self.chunks, self.vectors = chunks, vectors
        self.keywords = KeywordIndex([c.text for c in chunks])
        self.embed_query = embed_query or (lambda q: embed([q], "query")[0])

    def search(self, query: str, k: int = 4, mode: str = "hybrid") -> list[Chunk]:
        if mode not in ("vector", "keyword", "hybrid"):
            raise ValueError(f"unknown mode: {mode}")
        rankings = []
        if mode != "keyword":
            # Vectors have length 1, so the dot product is the cosine similarity.
            rankings.append(np.argsort(-(self.vectors @ self.embed_query(query)))[:30].tolist())
        if mode != "vector":
            scores = self.keywords.scores(query)
            rankings.append([i for i in np.argsort(-scores)[:30].tolist() if scores[i] > 0])
        return [self.chunks[i] for i in fuse(rankings)[:k]]
