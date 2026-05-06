from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from app.services.extractor import TranscriptSegment
from app.utils.text import normalize_whitespace


@dataclass(slots=True)
class TranscriptionResult:
    text: str
    segments: list[TranscriptSegment]


class WhisperTranscriber:
    def __init__(self, model_name: str = "base", device: str = "cpu", compute_type: str = "int8") -> None:
        self.model_name = model_name
        self.device = device
        self.compute_type = compute_type

    def transcribe(self, file_path: str | Path) -> TranscriptionResult:
        try:
            from faster_whisper import WhisperModel
        except ImportError as exc:  # pragma: no cover - optional dependency path
            raise RuntimeError(
                "Audio/video transcription requires the optional 'faster-whisper' package."
            ) from exc

        model = WhisperModel(self.model_name, device=self.device, compute_type=self.compute_type)
        segments_iter, _info = model.transcribe(str(file_path), vad_filter=True)

        segments = [
            TranscriptSegment(
                start_seconds=float(segment.start),
                end_seconds=float(segment.end),
                text=normalize_whitespace(segment.text),
            )
            for segment in segments_iter
            if normalize_whitespace(segment.text)
        ]
        text = " ".join(segment.text for segment in segments)
        return TranscriptionResult(text=text, segments=segments)
