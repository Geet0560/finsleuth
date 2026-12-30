import re
from collections import defaultdict
from typing import Iterable

import numpy as np
from rank_bm25 import BM25Okapi

from app.schemas import Evidence

TOKEN_RE = re.compile(r"[a-z0-9]+")


def tokenize(text: str) -> list[str]:
    return TOKEN_RE.findall(text.casefold())


class HybridRetriever:
    def __init__(self, evidence: list[Evidence], model_name: str):
        self.evidence = evidence
        self.lexical = BM25Okapi([tokenize(item.excerpt) for item in evidence]) if evidence else None
        self.model_name = model_name
        self.model = None
        self.vectors: np.ndarray | None = None
        self.faiss_index = None
        self.embedding_warning: str | None = None
        if evidence:
            try:
                from sentence_transformers import SentenceTransformer

                self.model = SentenceTransformer(model_name)
                self.vectors = np.asarray(self.model.encode(
                    [item.excerpt for item in evidence], normalize_embeddings=True, show_progress_bar=False
                ))
                try:
                    import faiss

                    self.faiss_index = faiss.IndexFlatIP(self.vectors.shape[1])
                    self.faiss_index.add(self.vectors.astype(np.float32))
                except ImportError:
                    self.faiss_index = None
            except Exception as exc:
                self.embedding_warning = f"Dense embedding model unavailable ({type(exc).__name__}); using BM25 evidence only."

    def _eligible(self, item: Evidence, filters: dict[str, str] | None) -> bool:
        filters = filters or {}
        return (
            (not filters.get("cik") or item.company_cik == filters["cik"])
            and (not filters.get("form") or item.form == filters["form"])
            and (not filters.get("kind") or item.kind == filters["kind"])
            and (not filters.get("period_end") or (item.period_end and item.period_end.isoformat() == filters["period_end"]))
        )

    def search(
        self,
        query: str,
        top_k: int = 5,
        filters: dict[str, str] | None = None,
        mode: str = "hybrid",
    ) -> list[Evidence]:
        eligible = [i for i, item in enumerate(self.evidence) if self._eligible(item, filters)]
        if not eligible:
            return []
        lexical_scores: dict[int, float] = {}
        if self.lexical:
            scores = self.lexical.get_scores(tokenize(query))
            lexical_scores = {i: float(scores[i]) for i in eligible}
        lexical_rank = sorted(
            (i for i in eligible if abs(lexical_scores.get(i, 0)) > 1e-12),
            key=lambda i: lexical_scores[i],
            reverse=True,
        )

        dense_rank: list[int] = []
        if self.model is not None and self.vectors is not None:
            query_vector = np.asarray(self.model.encode([query], normalize_embeddings=True, show_progress_bar=False))[0]
            if self.faiss_index is not None:
                scores, ranked_indices = self.faiss_index.search(
                    query_vector.astype(np.float32).reshape(1, -1), len(self.evidence)
                )
                dense_rank = [
                    int(index) for score, index in zip(scores[0], ranked_indices[0])
                    if int(index) in eligible and float(score) >= 0.25
                ]
            else:
                similarities = {i: float(np.dot(self.vectors[i], query_vector)) for i in eligible}
                dense_rank = sorted(
                    (i for i in eligible if similarities[i] >= 0.25),
                    key=lambda i: similarities[i],
                    reverse=True,
                )
        if mode == "bm25":
            ranked = lexical_rank
        elif mode == "dense":
            ranked = dense_rank
        elif mode == "hybrid":
            scores: dict[int, float] = defaultdict(float)
            for rank, index in enumerate(lexical_rank, 1):
                scores[index] += 1 / (60 + rank)
            for rank, index in enumerate(dense_rank, 1):
                scores[index] += 1 / (60 + rank)
            candidates = set(lexical_rank) | set(dense_rank)
            ranked = sorted(candidates, key=lambda index: scores[index], reverse=True)
        else:
            raise ValueError(f"Unsupported retrieval mode: {mode}")
        return [self.evidence[index] for index in ranked[:top_k]]


def reciprocal_rank_fusion(rankings: Iterable[list[str]], k: int = 60) -> list[str]:
    scores: dict[str, float] = defaultdict(float)
    for ranking in rankings:
        for rank, item_id in enumerate(ranking, 1):
            scores[item_id] += 1 / (k + rank)
    return sorted(scores, key=lambda item_id: scores[item_id], reverse=True)
