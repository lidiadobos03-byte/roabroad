import unittest

from retrieval import KnowledgeBaseRetriever


KNOWLEDGE_BASE = {
    "fallback_answer": "Nu am gasit inca un raspuns bun.",
    "faqs": [
        {
            "title": "National Insurance",
            "keywords": ["ni", "nino", "national insurance"],
            "answer": "National Insurance Number este folosit pentru taxe si contributii.",
        },
        {
            "title": "Sponsorship",
            "keywords": ["sponsorship", "sponsor", "skilled worker"],
            "answer": "Ai nevoie de un angajator autorizat pentru multe roluri sponsorizate.",
        },
    ],
}


class FakeSemanticBackend:
    def encode(self, texts: list[str]) -> list[list[float]]:
        vectors = []

        for text in texts:
            lowered = text.lower()

            if "contribut" in lowered or "insurance" in lowered or "nino" in lowered:
                vectors.append([1.0, 0.0, 0.0])
            elif "sponsor" in lowered or "skilled worker" in lowered:
                vectors.append([0.0, 1.0, 0.0])
            else:
                vectors.append([0.0, 0.0, 1.0])

        return vectors


class BrokenSemanticBackend:
    def __init__(self) -> None:
        raise RuntimeError("model unavailable")


class RetrievalTests(unittest.TestCase):
    def test_semantic_retrieval_handles_paraphrased_question(self) -> None:
        retriever = KnowledgeBaseRetriever(
            KNOWLEDGE_BASE,
            mode="semantic",
            semantic_backend=FakeSemanticBackend(),
        )

        result = retriever.find_answer("Cum obtin numarul pentru contributii cand ajung in UK?")

        self.assertEqual(result.matched_title, "National Insurance")
        self.assertEqual(result.method, "semantic")

    def test_auto_mode_falls_back_to_keyword_matching(self) -> None:
        retriever = KnowledgeBaseRetriever(
            KNOWLEDGE_BASE,
            mode="auto",
            semantic_backend=BrokenSemanticBackend,
        )

        result = retriever.find_answer("Am nevoie de sponsorship pentru Skilled Worker?")

        self.assertEqual(result.matched_title, "Sponsorship")
        self.assertEqual(result.method, "keyword")
        self.assertIn("keyword", retriever.status_badge.lower())

    def test_returns_fallback_when_no_match_exists(self) -> None:
        retriever = KnowledgeBaseRetriever(
            KNOWLEDGE_BASE,
            mode="keyword",
        )

        result = retriever.find_answer("Care este vremea in Londra?")

        self.assertEqual(result.method, "fallback")
        self.assertEqual(result.answer, KNOWLEDGE_BASE["fallback_answer"])


if __name__ == "__main__":
    unittest.main()
