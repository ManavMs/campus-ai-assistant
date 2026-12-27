"""Dual-mode local retriever: BM25 keyword baseline (v1) vs Hybrid BM25 + dense RRF (v2)."""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import List, Literal, Optional

import numpy as np
from rank_bm25 import BM25Okapi

from .config import (
    CANDIDATE_POOL,
    EMBED_CACHE_DIR,
    EMBED_MODEL_NAME,
    RRF_K,
    TOP_K,
)
from .ingest import Chunk, build_or_load_embeddings

RetrievalMode = Literal["bm25", "hybrid"]

_STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "has", "have",
    "how", "in", "is", "it", "many", "of", "on", "or", "that", "the", "their", "this",
    "to", "was", "were", "what", "when", "where", "which", "who", "will", "with", "does",
    "do", "did", "can", "about", "there", "listed", "document", "according", "mentioned",
}


def tokenize(text: str) -> List[str]:
    """Lowercase alphanumeric tokenizer keeping course codes like PC208, BS101, AU202."""
    raw = re.findall(r"[a-z0-9&+#-]+", text.lower())
    out: List[str] = []
    for tok in raw:
        t = tok.strip("-")
        if len(t) <= 1 or t in _STOPWORDS:
            continue
        out.append(t)
    return out


@dataclass
class RetrievedPassage:
    rank: int
    chunk_id: int
    pdf_page: int
    printed_page: str
    section_hint: str
    text: str
    score: float
    bm25_score: float
    dense_score: float
    mode: str


class DocumentRetriever:
    def __init__(self, chunks: List[Chunk], fingerprint: str, enable_dense: bool = True):
        self.chunks = chunks
        self.fingerprint = fingerprint
        self._tokenized = [tokenize(c.text) for c in chunks]
        self._bm25 = BM25Okapi(self._tokenized)

        self._embeddings: Optional[np.ndarray] = None
        self._embedder = None
        if enable_dense:
            self._embeddings = build_or_load_embeddings(chunks, fingerprint)

    def _get_embedder(self):
        if self._embedder is None:
            from fastembed import TextEmbedding

            EMBED_CACHE_DIR.mkdir(parents=True, exist_ok=True)
            self._embedder = TextEmbedding(model_name=EMBED_MODEL_NAME, cache_dir=str(EMBED_CACHE_DIR))
        return self._embedder

    def _dense_scores(self, query: str) -> np.ndarray:
        if self._embeddings is None:
            self._embeddings = build_or_load_embeddings(self.chunks, self.fingerprint)
        embedder = self._get_embedder()
        qvec = np.asarray(next(iter(embedder.embed([query]))), dtype=np.float32)
        norm = np.linalg.norm(qvec)
        if norm > 0:
            qvec = qvec / norm
        return self._embeddings @ qvec

    def retrieve(
        self,
        query: str,
        mode: RetrievalMode = "hybrid",
        top_k: int = TOP_K,
    ) -> List[RetrievedPassage]:
        q_tokens = tokenize(query)
        bm25_scores = np.asarray(self._bm25.get_scores(q_tokens), dtype=np.float32)

        if mode == "bm25":
            order = np.argsort(-bm25_scores)[:top_k]
            return [
                RetrievedPassage(
                    rank=i + 1,
                    chunk_id=self.chunks[idx].chunk_id,
                    pdf_page=self.chunks[idx].pdf_page,
                    printed_page=self.chunks[idx].printed_page,
                    section_hint=self.chunks[idx].section_hint,
                    text=self.chunks[idx].text,
                    score=round(float(bm25_scores[idx]), 4),
                    bm25_score=round(float(bm25_scores[idx]), 4),
                    dense_score=0.0,
                    mode="bm25",
                )
                for i, idx in enumerate(order)
            ]

        # Hybrid: Reciprocal Rank Fusion over BM25 + Dense Semantic Embeddings
        dense_scores = self._dense_scores(query)
        bm25_top = np.argsort(-bm25_scores)[:CANDIDATE_POOL]
        dense_top = np.argsort(-dense_scores)[:CANDIDATE_POOL]

        rrf: dict[int, float] = {}
        for rank, idx in enumerate(bm25_top):
            i = int(idx)
            rrf[i] = rrf.get(i, 0.0) + 1.0 / (RRF_K + rank + 1)
        for rank, idx in enumerate(dense_top):
            i = int(idx)
            rrf[i] = rrf.get(i, 0.0) + 1.0 / (RRF_K + rank + 1)

        fused = sorted(rrf.items(), key=lambda kv: kv[1], reverse=True)[:top_k]
        return [
            RetrievedPassage(
                rank=i + 1,
                chunk_id=self.chunks[idx].chunk_id,
                pdf_page=self.chunks[idx].pdf_page,
                printed_page=self.chunks[idx].printed_page,
                section_hint=self.chunks[idx].section_hint,
                text=self.chunks[idx].text,
                score=round(float(score), 5),
                bm25_score=round(float(bm25_scores[idx]), 4),
                dense_score=round(float(dense_scores[idx]), 4),
                mode="hybrid",
            )
            for i, (idx, score) in enumerate(fused)
        ]
