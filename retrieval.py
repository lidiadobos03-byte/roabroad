from __future__ import annotations

from dataclasses import dataclass
import math
import unicodedata
from typing import Protocol


DEFAULT_MODEL_NAME = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
DEFAULT_FALLBACK_ANSWER = (
    "Inca invat raspunsuri noi. Incearca o intrebare mai clara sau scrie `topics`."
)
SEMANTIC_SCORE_THRESHOLD = 0.35


def normalize_text(text: str) -> str:
    normalized = unicodedata.normalize("NFD", text.lower())
    return "".join(char for char in normalized if unicodedata.category(char) != "Mn")


def tokenize(text: str) -> list[str]:
    cleaned = normalize_text(text)
    translation_table = str.maketrans({char: " " for char in ",.!?;:/\\()[]{}'\"-"})
    return [token for token in cleaned.translate(translation_table).split() if token]


def build_search_text(item: dict) -> str:
    parts = [
        item.get("title", ""),
        " ".join(item.get("keywords", [])),
        item.get("answer", ""),
    ]
    return " ".join(part for part in parts if part)


def vector_magnitude(values: list[float]) -> float:
    return math.sqrt(sum(value * value for value in values))


def cosine_similarity(left: list[float], right: list[float]) -> float:
    left_magnitude = vector_magnitude(left)
    right_magnitude = vector_magnitude(right)

    if left_magnitude == 0 or right_magnitude == 0:
        return 0.0

    dot_product = sum(left_value * right_value for left_value, right_value in zip(left, right))
    return dot_product / (left_magnitude * right_magnitude)


@dataclass(frozen=True)
class RetrievalResult:
    answer: str
    matched_title: str | None
    method: str
    score: float | None = None


class EmbeddingBackend(Protocol):
    def encode(self, texts: list[str]) -> list[list[float]]:
        ...


class SentenceTransformerBackend:
    def __init__(self, model_name: str = DEFAULT_MODEL_NAME) -> None:
        from sentence_transformers import SentenceTransformer

        self.model = SentenceTransformer(model_name)

    def encode(self, texts: list[str]) -> list[list[float]]:
        embeddings = self.model.encode(texts, convert_to_numpy=True)
        return [embedding.tolist() for embedding in embeddings]


class KeywordRetriever:
    def __init__(self, faqs: list[dict]) -> None:
        self.faqs = faqs

    def match(self, question: str) -> tuple[dict | None, float]:
        normalized_question = normalize_text(question)
        question_tokens = set(tokenize(question))
        best_match = None
        best_score = 0.0

        for item in self.faqs:
            title_tokens = set(tokenize(item.get("title", "")))
            keyword_hits = 0

            for keyword in item.get("keywords", []):
                if normalize_text(keyword) in normalized_question:
                    keyword_hits += 1

            token_overlap = len(question_tokens & title_tokens)
            score = float(keyword_hits * 3 + token_overlap)

            if score > best_score:
                best_score = score
                best_match = item

        return best_match, best_score


class SemanticRetriever:
    def __init__(
        self,
        faqs: list[dict],
        *,
        backend: EmbeddingBackend,
        threshold: float = SEMANTIC_SCORE_THRESHOLD,
    ) -> None:
        self.faqs = faqs
        self.backend = backend
        self.threshold = threshold
        self.document_texts = [build_search_text(item) for item in faqs]
        self.document_embeddings = self.backend.encode(self.document_texts)

    def match(self, question: str) -> tuple[dict | None, float]:
        if not self.faqs:
            return None, 0.0

        query_embedding = self.backend.encode([question])[0]
        best_index = -1
        best_score = -1.0

        for index, document_embedding in enumerate(self.document_embeddings):
            score = cosine_similarity(query_embedding, document_embedding)

            if score > best_score:
                best_score = score
                best_index = index

        if best_index == -1 or best_score < self.threshold:
            return None, best_score

        return self.faqs[best_index], best_score


class KnowledgeBaseRetriever:
    def __init__(
        self,
        knowledge_base: dict,
        *,
        mode: str = "auto",
        semantic_backend: EmbeddingBackend | None = None,
        model_name: str = DEFAULT_MODEL_NAME,
    ) -> None:
        self.knowledge_base = knowledge_base
        self.mode = mode
        self.model_name = model_name
        self.keyword_retriever = KeywordRetriever(knowledge_base.get("faqs", []))
        self.semantic_retriever: SemanticRetriever | None = None
        self.status_badge = "Keyword fallback"
        self.status_detail = "Semantic retrieval indisponibil, folosesc keyword matching."

        if mode in {"auto", "semantic"}:
            try:
                backend = semantic_backend or SentenceTransformerBackend(model_name)
                self.semantic_retriever = SemanticRetriever(
                    knowledge_base.get("faqs", []),
                    backend=backend,
                )
                self.status_badge = "Semantic search"
                self.status_detail = f"Retrieval semantic activ cu modelul {model_name}."
            except Exception as error:
                self.status_detail = (
                    "Semantic retrieval indisponibil in acest mediu, folosesc keyword matching. "
                    f"Detaliu: {error}"
                )

        if mode == "keyword":
            self.status_detail = "Semantic retrieval dezactivat explicit, folosesc keyword matching."

    def find_answer(self, question: str) -> RetrievalResult:
        fallback_answer = self.knowledge_base.get("fallback_answer", DEFAULT_FALLBACK_ANSWER)

        if self.semantic_retriever is not None:
            best_match, score = self.semantic_retriever.match(question)
            if best_match:
                return RetrievalResult(
                    answer=best_match["answer"],
                    matched_title=best_match.get("title"),
                    method="semantic",
                    score=score,
                )

        best_match, score = self.keyword_retriever.match(question)
        if best_match:
            return RetrievalResult(
                answer=best_match["answer"],
                matched_title=best_match.get("title"),
                method="keyword",
                score=score,
            )

        return RetrievalResult(
            answer=fallback_answer,
            matched_title=None,
            method="fallback",
            score=None,
        )


def build_retriever(
    knowledge_base: dict,
    *,
    mode: str = "auto",
    semantic_backend: EmbeddingBackend | None = None,
    model_name: str = DEFAULT_MODEL_NAME,
) -> KnowledgeBaseRetriever:
    return KnowledgeBaseRetriever(
        knowledge_base,
        mode=mode,
        semantic_backend=semantic_backend,
        model_name=model_name,
    )
