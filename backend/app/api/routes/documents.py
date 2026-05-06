from __future__ import annotations

from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.db.session import get_db
from app.schemas.document import (
    ChatRequest,
    ChatResponse,
    DocumentRead,
    SummaryResponse,
    TimestampMatch,
    TimestampResponse,
    UploadResponse,
)
from app.services.document_service import DocumentService

router = APIRouter(prefix="/documents", tags=["documents"])


def _service() -> DocumentService:
    return DocumentService(get_settings())


@router.post("/upload", response_model=UploadResponse)
async def upload_document(
    request: Request,
    file: UploadFile = File(...),
    session: AsyncSession = Depends(get_db),
) -> UploadResponse:
    service = _service()
    processed = await service.process_upload(session, file, str(request.base_url).rstrip("/"))
    document = await service.get_document(session, processed.document.id)
    return UploadResponse(document=DocumentRead.model_validate(document))


@router.get("", response_model=list[DocumentRead])
async def list_documents(session: AsyncSession = Depends(get_db)) -> list[DocumentRead]:
    service = _service()
    documents = await service.list_documents(session)
    return [DocumentRead.model_validate(document) for document in documents]


@router.get("/{document_id}", response_model=DocumentRead)
async def get_document(document_id: str, session: AsyncSession = Depends(get_db)) -> DocumentRead:
    service = _service()
    document = await service.get_document(session, document_id)
    return DocumentRead.model_validate(document)


@router.post("/{document_id}/summary", response_model=SummaryResponse)
async def summarize_document(document_id: str, session: AsyncSession = Depends(get_db)) -> SummaryResponse:
    service = _service()
    document = await service.get_document(session, document_id)
    summary = await service.summarize(session, document)
    return SummaryResponse(document_id=document.id, summary=summary)


@router.post("/{document_id}/chat", response_model=ChatResponse)
async def chat_with_document(
    document_id: str,
    payload: ChatRequest,
    request: Request,
    session: AsyncSession = Depends(get_db),
) -> ChatResponse:
    service = _service()
    document = await service.get_document(session, document_id)
    answer, matches = await service.answer_question(session, document, payload.question)
    summary = await service.summarize(session, document)
    return ChatResponse(
        document_id=document.id,
        question=payload.question,
        answer=answer,
        summary=summary,
        matches=[TimestampMatch(**match) for match in matches],
        media_url=f"{str(request.base_url).rstrip('/')}/api/documents/{document.id}/media" if document.document_type == "media" else None,
    )


@router.post("/{document_id}/chat/stream")
async def stream_chat_with_document(
    document_id: str,
    payload: ChatRequest,
    session: AsyncSession = Depends(get_db),
) -> StreamingResponse:
    service = _service()
    document = await service.get_document(session, document_id)

    async def event_stream():
        async for piece in service.stream_answer(document, payload.question):
            yield f"data: {piece}\n\n"
        yield "data: [DONE]\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")


@router.get("/{document_id}/timestamps", response_model=TimestampResponse)
async def timestamps(document_id: str, query: str, session: AsyncSession = Depends(get_db)) -> TimestampResponse:
    service = _service()
    document = await service.get_document(session, document_id)
    matches = service.locate_timestamps(document, query)
    return TimestampResponse(
        document_id=document.id,
        query=query,
        matches=[TimestampMatch(**match) for match in matches],
    )


@router.get("/{document_id}/media")
async def media_file(document_id: str, session: AsyncSession = Depends(get_db)):
    service = _service()
    document = await service.get_document(session, document_id)
    if not document.storage_path:
        raise HTTPException(status_code=404, detail="Media file not available")
    return FileResponse(path=document.storage_path, media_type=document.content_type, filename=document.filename)
