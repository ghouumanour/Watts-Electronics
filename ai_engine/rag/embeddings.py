from __future__ import annotations

import numpy as np
from sklearn.feature_extraction.text import HashingVectorizer

EMBEDDING_DIM = 256


class LocalHashingEmbeddingProvider:
    """
    Lightweight deterministic 256-dim dense embedding provider combining
    word n-grams (1,2) and character n-grams (3,5) for French/English industrial text.
    Produces L2-normalized vectors compatible with pgvector VECTOR(256).
    """

    def __init__(self, dim: int = EMBEDDING_DIM) -> None:
        self.dim = dim
        self._word_vec = HashingVectorizer(
            n_features=dim,
            ngram_range=(1, 2),
            alternate_sign=True,
            norm=None,
            lowercase=True,
        )
        self._char_vec = HashingVectorizer(
            n_features=dim,
            analyzer="char_wb",
            ngram_range=(3, 5),
            alternate_sign=True,
            norm=None,
            lowercase=True,
        )

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        w = self._word_vec.transform(texts).toarray()
        c = self._char_vec.transform(texts).toarray()
        combined = 0.65 * w + 0.35 * c
        norms = np.linalg.norm(combined, axis=1, keepdims=True)
        norms = np.where(norms == 0.0, 1.0, norms)
        normalized = combined / norms
        return [[round(float(v), 6) for v in row] for row in normalized]

    def embed_query(self, text: str) -> list[float]:
        return self.embed_texts([text])[0]
