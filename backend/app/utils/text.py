from __future__ import annotations

import re
from dataclasses import dataclass


_WORD_RE = re.compile(r"\b\w+\b", re.UNICODE)
_SENTENCE_RE = re.compile(r"(?<=[.!?])\s+")


@dataclass(slots=True)
class RankedChunk:
    score: float
    chunk_index: int
    text: str
    start_seconds: float | None = None
    end_seconds: float | None = None


def normalize_whitespace(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def tokenize(text: str) -> set[str]:
    return {token.lower() for token in _WORD_RE.findall(text)}


def split_sentences(text: str) -> list[str]:
    cleaned = normalize_whitespace(text)
    if not cleaned:
        return []
    parts = _SENTENCE_RE.split(cleaned)
    return [part.strip() for part in parts if part.strip()]


def chunk_text(text: str, max_chars: int = 900) -> list[str]:
    sentences = split_sentences(text)
    if not sentences:
        return []

    chunks: list[str] = []
    buffer: list[str] = []
    current_len = 0

    for sentence in sentences:
        if not buffer:
            buffer.append(sentence)
            current_len = len(sentence)
            continue

        projected = current_len + 1 + len(sentence)
        if projected <= max_chars:
            buffer.append(sentence)
            current_len = projected
            continue

        chunks.append(" ".join(buffer))
        buffer = [sentence]
        current_len = len(sentence)

    if buffer:
        chunks.append(" ".join(buffer))

    return chunks


def rank_chunks(question: str, chunks: list[tuple[int, str, float | None, float | None]]) -> list[RankedChunk]:
    question_tokens = tokenize(question)
    ranked: list[RankedChunk] = []

    for chunk_index, text, start_seconds, end_seconds in chunks:
        chunk_tokens = tokenize(text)
        overlap = question_tokens & chunk_tokens
        score = float(len(overlap))
        if score == 0.0 and question_tokens:
            score = sum(token in text.lower() for token in question_tokens) * 0.1
        ranked.append(
            RankedChunk(
                score=score,
                chunk_index=chunk_index,
                text=text,
                start_seconds=start_seconds,
                end_seconds=end_seconds,
            )
        )

    ranked.sort(key=lambda item: (item.score, -item.chunk_index), reverse=True)
    return ranked


def summarize_text(text: str, max_sentences: int = 3) -> str:
    sentences = split_sentences(text)
    if not sentences:
        return "No meaningful text was extracted from the upload."
    selected = sentences[:max_sentences]
    return " ".join(selected)


def answer_from_context(question: str, context_chunks: list[str]) -> str:
    if not context_chunks:
        return "I could not find enough relevant content in the uploaded file to answer that question."

    question_tokens = tokenize(question)
    best_sentences: list[str] = []
    for chunk in context_chunks:
        for sentence in split_sentences(chunk):
            sentence_tokens = tokenize(sentence)
            if question_tokens & sentence_tokens:
                best_sentences.append(sentence)

    if best_sentences:
        return " ".join(best_sentences[:2])

    sentences = split_sentences(context_chunks[0])
    return sentences[0] if sentences else context_chunks[0]
