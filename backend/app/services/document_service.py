from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from fastapi import HTTPException, UploadFile
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.config import Settings
from app.db.models import Document, DocumentChunk
from app.services.extractor import DocumentTextExtractor, TranscriptSegment
from app.services.gemini_client import GeminiClient
from app.services.storage import build_storage_path, save_upload_file
from app.services.transcriber import WhisperTranscriber
from app.utils.text import chunk_text, rank_chunks


MEDIA_MIME_PREFIXES = ("audio/", "video/")


@dataclass(slots=True)
class ProcessedDocument:
    document: Document
    media_url: str | None


class DocumentService:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.extractor = DocumentTextExtractor()
        self.llm = GeminiClient(settings.gemini_api_key, settings.gemini_model)
        self._transcriber: WhisperTranscriber | None = None

    def _transcriber_instance(self) -> WhisperTranscriber:
        if self._transcriber is None:
            self._transcriber = WhisperTranscriber(
                model_name=self.settings.transcribe_model,
                device=self.settings.transcribe_device,
                compute_type=self.settings.transcribe_compute_type,
            )
        return self._transcriber

    async def process_upload(self, session: AsyncSession, upload: UploadFile, base_url: str) -> ProcessedDocument:
        document_type = self._detect_document_type(upload.content_type or "", upload.filename or "")
        document = Document(
            filename=upload.filename or "uploaded-file",
            content_type=upload.content_type or "application/octet-stream",
            document_type=document_type,
            storage_path="",
            extracted_text="",
            status="processing",
        )
        session.add(document)
        await session.flush()

        destination = build_storage_path(self.settings.storage_dir, document.id, upload.filename or "uploaded-file")
        await save_upload_file(upload, destination)
        document.storage_path = str(destination)

        extracted_text, segments = await self._extract_content(destination, document_type, upload.content_type or "")
        document.extracted_text = extracted_text
        document.status = "processed"

        await session.execute(delete(DocumentChunk).where(DocumentChunk.document_id == document.id))
        for index, segment in enumerate(segments):
            session.add(
                DocumentChunk(
                    document_id=document.id,
                    chunk_index=index,
                    text=segment.text,
                    start_seconds=segment.start_seconds,
                    end_seconds=segment.end_seconds,
                )
            )

        await session.commit()
        await session.refresh(document)
        media_url = f"{base_url}/api/documents/{document.id}/media"
        return ProcessedDocument(document=document, media_url=media_url)

    async def get_document(self, session: AsyncSession, document_id: str) -> Document:
        statement = (
            select(Document)
            .where(Document.id == document_id)
            .options(selectinload(Document.chunks))
        )
        result = await session.execute(statement)
        document = result.scalar_one_or_none()
        if document is None:
            raise HTTPException(status_code=404, detail="Document not found")
        return document

    async def list_documents(self, session: AsyncSession) -> list[Document]:
        result = await session.execute(
            select(Document).options(selectinload(Document.chunks)).order_by(Document.created_at.desc())
        )
        return list(result.scalars().all())

    async def summarize(self, session: AsyncSession, document: Document) -> str:
        if document.summary:
            return document.summary

        summary = await self.llm.summarize(document.extracted_text[: self.settings.max_summary_chars])
        document.summary = summary
        await session.commit()
        await session.refresh(document)
        return summary

    async def answer_question(self, session: AsyncSession, document: Document, question: str) -> tuple[str, list[dict[str, float | None | int | str]]]:
        chunks = self._chunk_payload(document)
        ranked = rank_chunks(question, chunks)
        context_chunks = [item.text for item in ranked[: self.settings.max_context_chunks]]
        answer = await self.llm.answer(question, context_chunks)

        matches = [
            {
                "chunk_index": item.chunk_index,
                "start_seconds": item.start_seconds,
                "end_seconds": item.end_seconds,
                "text": item.text,
                "score": item.score,
            }
            for item in ranked[: self.settings.max_context_chunks]
            if item.score > 0
        ]
        return answer, matches

    def locate_timestamps(self, document: Document, query: str) -> list[dict[str, float | None | int | str]]:
        chunks = self._chunk_payload(document)
        ranked = rank_chunks(query, chunks)
        return [
            {
                "chunk_index": item.chunk_index,
                "start_seconds": item.start_seconds,
                "end_seconds": item.end_seconds,
                "text": item.text,
                "score": item.score,
            }
            for item in ranked
            if item.score > 0
        ]

    async def stream_answer(self, document: Document, question: str):
        chunks = self._chunk_payload(document)
        ranked = rank_chunks(question, chunks)
        context_chunks = [item.text for item in ranked[: self.settings.max_context_chunks]]
        async for piece in self.llm.stream_answer(question, context_chunks):
            yield piece

    def _chunk_payload(self, document: Document) -> list[tuple[int, str, float | None, float | None]]:
        payload = [
            (chunk.chunk_index, chunk.text, chunk.start_seconds, chunk.end_seconds)
            for chunk in document.chunks
        ]
        if payload:
            return payload

        fallback_chunks = chunk_text(document.extracted_text)
        return [(index, text, None, None) for index, text in enumerate(fallback_chunks)]

    async def _extract_content(
        self,
        file_path: Path,
        document_type: str,
        content_type: str,
    ) -> tuple[str, list[TranscriptSegment]]:
        if document_type == "media":
            try:
                transcription = self._transcriber_instance().transcribe(file_path)
            except RuntimeError as exc:
                raise HTTPException(status_code=400, detail=str(exc)) from exc
            return transcription.text, transcription.segments

        extracted = self.extractor.extract(file_path, content_type)
        return extracted.text, extracted.segments

    def _detect_document_type(self, content_type: str, filename: str) -> str:
        content_type = (content_type or "").lower()
        filename = filename.lower()
        if "pdf" in content_type or filename.endswith(".pdf"):
            return "pdf"
        if content_type.startswith(MEDIA_MIME_PREFIXES):
            return "media"
        if filename.endswith((".mp3", ".wav", ".m4a", ".mp4", ".mov", ".webm")):
            return "media"
        return "text"
