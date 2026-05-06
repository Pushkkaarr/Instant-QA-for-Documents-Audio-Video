from __future__ import annotations

from io import BytesIO

from app.main import app


def test_health_endpoint(client) -> None:
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_upload_chat_and_summary(client) -> None:
    from app.services.extractor import ExtractedContent, TranscriptSegment
    from app.services import extractor as extractor_module

    original_extract = extractor_module.DocumentTextExtractor.extract

    def fake_extract(self, _file_path, _content_type, max_chunk_chars=900):
        return ExtractedContent(
            text="Gemini helps answer questions.",
            segments=[TranscriptSegment(start_seconds=None, end_seconds=None, text="Gemini helps answer questions.")],
        )

    extractor_module.DocumentTextExtractor.extract = fake_extract
    try:
        upload = client.post(
            "/api/documents/upload",
            files={"file": ("sample.pdf", BytesIO(b"%PDF-1.4 fake"), "application/pdf")},
        )
    finally:
        def test_health_endpoint(client) -> None:
    assert upload.status_code == 200
    document = upload.json()["document"]
    document_id = document["id"]

    summary = client.post(f"/api/documents/{document_id}/summary")
    assert summary.status_code == 200
    assert summary.json()["summary"]

    chat = client.post(f"/api/documents/{document_id}/chat", json={"question": "What does Gemini do?"})
    assert chat.status_code == 200
    payload = chat.json()
    assert payload["answer"]
    assert payload["document_id"] == document_id


def test_timestamps_and_media_and_stream(client, tmp_path) -> None:
    wav_path = tmp_path / "audio.wav"
    wav_path.write_bytes(b"fake-audio")

    class FakeTranscriber:
        def transcribe(self, _file_path):
            from app.services.extractor import TranscriptSegment

            return type(
                "TranscriptionResult",
                (),
                {
                    "text": "Topic one begins at 10 seconds.",
                    "segments": [TranscriptSegment(10.0, 20.0, "Topic one begins at 10 seconds.")],
                },
            )()

    from app.services.document_service import DocumentService

    real_instance_method = DocumentService._transcriber_instance

    def fake_instance(self):
        return FakeTranscriber()

    DocumentService._transcriber_instance = fake_instance
    try:
        upload = client.post(
            "/api/documents/upload",
            files={"file": ("sample.wav", wav_path.read_bytes(), "audio/wav")},
        )
        assert upload.status_code == 200
        document_id = upload.json()["document"]["id"]

        timestamps = client.get(f"/api/documents/{document_id}/timestamps", params={"query": "topic one"})
        assert timestamps.status_code == 200
        assert timestamps.json()["matches"]

        media = client.get(f"/api/documents/{document_id}/media")
        assert media.status_code == 200

        stream = client.post(f"/api/documents/{document_id}/chat/stream", json={"question": "topic one"})
        assert stream.status_code == 200
        assert "[DONE]" in stream.text
    finally:
        DocumentService._transcriber_instance = real_instance_method
