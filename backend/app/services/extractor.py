from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from pypdf import PdfReader

from app.utils.text import chunk_text, normalize_whitespace


@dataclass(slots=True)
class TranscriptSegment:
    start_seconds: float | None
    end_seconds: float | None
    text: str


@dataclass(slots=True)
class ExtractedContent:
    text: str
    segments: list[TranscriptSegment]


class DocumentTextExtractor:
    def extract(self, file_path: str | Path, content_type: str, max_chunk_chars: int = 900) -> ExtractedContent:
        path = Path(file_path)
        lower_name = path.suffix.lower()
        content_type = (content_type or "").lower()

        if "pdf" in content_type or lower_name == ".pdf":
            return self._extract_pdf(path, max_chunk_chars=max_chunk_chars)

        return self._extract_text_file(path, max_chunk_chars=max_chunk_chars)

    def _extract_pdf(self, path: Path, max_chunk_chars: int) -> ExtractedContent:
        reader = PdfReader(str(path))
        text = "\n".join(page.extract_text() or "" for page in reader.pages)
        normalized = normalize_whitespace(text)
        chunks = chunk_text(normalized, max_chars=max_chunk_chars)
        segments = [TranscriptSegment(start_seconds=None, end_seconds=None, text=chunk) for chunk in chunks]
        return ExtractedContent(text=normalized, segments=segments)

    def _extract_text_file(self, path: Path, max_chunk_chars: int) -> ExtractedContent:
        text = path.read_text(encoding="utf-8", errors="ignore")
        normalized = normalize_whitespace(text)
        chunks = chunk_text(normalized, max_chars=max_chunk_chars)
        segments = [TranscriptSegment(start_seconds=None, end_seconds=None, text=chunk) for chunk in chunks]
        return ExtractedContent(text=normalized, segments=segments)
