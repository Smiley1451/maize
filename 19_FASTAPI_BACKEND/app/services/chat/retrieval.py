from __future__ import annotations
from pathlib import Path
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from .indexer import ProjectIndexer

class Retriever:
    def __init__(self, top_k: int = 8, min_score: float = 0.02):
        self.chunks: list[dict] = []
        self.vectorizer = None
        self.matrix = None
        self.top_k = top_k
        self.min_score = min_score
        self.refresh()

    def refresh(self):
        self.chunks = ProjectIndexer.load_chunks()
        texts = [c.get("text", "") for c in self.chunks]
        if not texts:
            self.vectorizer = None
            self.matrix = None
            return
        self.vectorizer = TfidfVectorizer(ngram_range=(1, 2), min_df=1, sublinear_tf=True)
        self.matrix = self.vectorizer.fit_transform(texts)

    def search(
        self,
        query: str,
        top_k: int | None = None,
        stage: str | None = None,
        source_type: str | None = None,
        min_score: float | None = None,
    ) -> list[dict]:
        k = top_k or self.top_k
        threshold = self.min_score if min_score is None else min_score

        q = (query or "").strip()
        if not q or not self.chunks or self.vectorizer is None or self.matrix is None:
            return []

        candidate_idx = list(range(len(self.chunks)))
        if stage:
            candidate_idx = [
                i for i in candidate_idx
                if str(self.chunks[i].get("path", "")).split("/", 1)[0].casefold() == stage.casefold()
            ]
        if source_type:
            candidate_idx = [
                i for i in candidate_idx
                if self.chunks[i].get("source_type") == source_type
            ]

        if not candidate_idx:
            return []

        qv = self.vectorizer.transform([q])
        sims = cosine_similarity(qv, self.matrix[candidate_idx]).ravel()
        order = np.argsort(-sims)

        out = []
        for pos in order:
            score = float(sims[int(pos)])
            if score < threshold:
                break
            i = candidate_idx[int(pos)]
            c = self.chunks[i]
            rank = len(out) + 1
            out.append({**c, "score": score, "rank": rank})
            if len(out) >= k:
                break
        return out

    @staticmethod
    def source_label(chunk: dict) -> str:
        path = str(chunk.get("path", "unknown")).replace("\\", "/")
        label = f"{path}"
        if chunk.get("page") is not None:
            label += f" (page {chunk['page']})"
        elif chunk.get("row") is not None:
            label += f" (row {chunk['row']})"
        return label

    @staticmethod
    def source_dict(chunk: dict) -> dict:
        return {
            "path": str(chunk.get("path", "unknown")).replace("\\", "/"),
            "page": chunk.get("page"),
            "row": chunk.get("row"),
            "source_type": chunk.get("source_type"),
            "score": round(float(chunk.get("score", 0.0)), 4),
            "rank": chunk.get("rank"),
            "label": Retriever.source_label(chunk),
        }
