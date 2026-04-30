from __future__ import annotations

import re
from collections import Counter
from typing import Optional

from app.config import Settings
from app.models import ConversationInsights, Keyword


SENTENCE_RE = re.compile(r"(?<=[.!?])\s+")
TOKEN_RE = re.compile(r"[A-Za-z][A-Za-z0-9'-]{2,}")
ACTION_RE = re.compile(
    r"\b(?:action item|todo|follow up|we need to|let's|please|next step|assign|owner)\b",
    re.IGNORECASE,
)
STOP_WORDS = {
    "about",
    "after",
    "again",
    "against",
    "also",
    "and",
    "because",
    "been",
    "before",
    "being",
    "between",
    "both",
    "but",
    "can",
    "could",
    "did",
    "does",
    "doing",
    "down",
    "during",
    "each",
    "few",
    "for",
    "from",
    "had",
    "has",
    "have",
    "having",
    "into",
    "its",
    "just",
    "more",
    "most",
    "our",
    "out",
    "over",
    "same",
    "should",
    "some",
    "such",
    "than",
    "that",
    "the",
    "their",
    "then",
    "there",
    "these",
    "they",
    "this",
    "through",
    "too",
    "under",
    "until",
    "very",
    "was",
    "were",
    "what",
    "when",
    "where",
    "which",
    "while",
    "who",
    "will",
    "with",
    "would",
    "you",
    "your",
}


class ConversationAnalyzer:
    """Extracts lightweight conversation intelligence without external APIs."""

    def __init__(self, settings: Settings):
        self.settings = settings

    def analyze(self, text: str, languages: Optional[list[str]] = None) -> ConversationInsights:
        sentences = self._sentences(text)
        return ConversationInsights(
            keywords=self.extract_keywords(text),
            summary=self.summarize(sentences),
            action_items=self.extract_action_items(sentences),
            languages=languages or [],
        )

    def extract_keywords(self, text: str) -> list[Keyword]:
        if not text.strip():
            return []

        tokens = [
            token.lower()
            for token in TOKEN_RE.findall(text)
            if token.lower() not in STOP_WORDS
        ]
        unigrams = Counter(tokens)
        bigrams = Counter(
            f"{left} {right}"
            for left, right in zip(tokens, tokens[1:])
            if left not in STOP_WORDS and right not in STOP_WORDS
        )
        scores: Counter[str] = Counter()
        scores.update({token: count for token, count in unigrams.items()})
        scores.update({phrase: count * 1.4 for phrase, count in bigrams.items()})
        total = sum(scores.values()) or 1

        return [
            Keyword(text=word, score=round(count / total, 4))
            for word, count in scores.most_common(self.settings.max_keywords)
        ]

    def summarize(self, sentences: list[str]) -> str:
        if not sentences:
            return ""
        if len(sentences) <= self.settings.summary_sentences:
            return " ".join(sentences)

        token_counts = Counter(
            token.lower()
            for sentence in sentences
            for token in TOKEN_RE.findall(sentence)
            if token.lower() not in STOP_WORDS
        )
        if not token_counts:
            return " ".join(sentences[: self.settings.summary_sentences])

        scored = []
        for index, sentence in enumerate(sentences):
            score = sum(token_counts[token.lower()] for token in TOKEN_RE.findall(sentence))
            scored.append((score, index, sentence))

        selected = sorted(
            scored,
            key=lambda item: (item[0], -item[1]),
            reverse=True,
        )[: self.settings.summary_sentences]
        return " ".join(sentence for _, _, sentence in sorted(selected, key=lambda item: item[1]))

    def extract_action_items(self, sentences: list[str]) -> list[str]:
        return [sentence for sentence in sentences if ACTION_RE.search(sentence)]

    def _sentences(self, text: str) -> list[str]:
        normalized = " ".join(text.split())
        if not normalized:
            return []
        return [sentence.strip() for sentence in SENTENCE_RE.split(normalized) if sentence.strip()]
