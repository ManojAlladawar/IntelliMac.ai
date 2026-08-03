import math
import re
from typing import List

from backend.app.models.schemas import RAGGuideline
from backend.app.rag.knowledge_base import ENTERPRISE_KNOWLEDGE_BASE

VECTOR_DIM = 256
_STOPWORDS = {
    "a", "an", "the", "and", "or", "of", "in", "for", "on", "to", "with",
    "is", "are", "was", "were", "be", "been", "being", "all", "must", "each",
}


def _tokens(text: str) -> List[str]:
    words = re.findall(r"[a-z0-9_]+", text.lower())
    return [w for w in words if w not in _STOPWORDS]


def _ngrams(text: str, n: int = 2) -> List[str]:
    """Character n-grams make the embeddings robust to word inflection."""
    text = re.sub(r"[^a-z0-9]", "", text.lower())
    if len(text) < n:
        return [text] if text else []
    return [text[i : i + n] for i in range(len(text) - n + 1)]


class RAGVectorStore:
    """
    Lightweight dependency-free vector store.

    Documents are embedded into a fixed-size vector space using the hashing
    trick over word tokens and character n-grams. Retrieval ranks guidelines by
    cosine similarity against the query embedding, with a small category bonus.
    """

    def __init__(self) -> None:
        self.documents: List[RAGGuideline] = list(ENTERPRISE_KNOWLEDGE_BASE)

    def add_guideline(self, guideline: RAGGuideline) -> None:
        self.documents.append(guideline)

    def _embed(self, text: str) -> List[float]:
        vec = [0.0] * VECTOR_DIM
        for token in _tokens(text):
            h = abs(hash(token)) % VECTOR_DIM
            vec[h] += 1.0
        for gram in _ngrams(text, 2):
            h = abs(hash(gram)) % VECTOR_DIM
            vec[h] += 0.4
        return vec

    def _cosine(self, a: List[float], b: List[float]) -> float:
        dot = sum(x * y for x, y in zip(a, b))
        na = math.sqrt(sum(x * x for x in a))
        nb = math.sqrt(sum(y * y for y in b))
        if na == 0.0 or nb == 0.0:
            return 0.0
        return dot / (na * nb)

    def retrieve(self, query: str, top_k: int = 3) -> List[RAGGuideline]:
        if not self.documents:
            return []
        query_vec = self._embed(query)
        query_words = set(_tokens(query))

        scored = []
        for doc in self.documents:
            text = f"{doc.title} {doc.category} {doc.content} {' '.join(doc.applied_rules)}"
            score = self._cosine(query_vec, self._embed(text))
            if any(w in doc.category.lower() for w in query_words):
                score += 0.08
            if any(w in doc.title.lower() for w in query_words):
                score += 0.05
            scored.append((score, doc))

        scored.sort(key=lambda x: x[0], reverse=True)
        return [doc for _, doc in scored[: max(1, min(top_k, len(scored)))]]

    def get_all(self) -> List[RAGGuideline]:
        return self.documents


rag_store = RAGVectorStore()
