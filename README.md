# AI-Powered Document & Multimedia Q&A

A full-stack demo for uploading PDFs, audio, and video files, then chatting with an AI assistant over the uploaded content.

## What it does

- Upload PDFs, audio, and video files
- Extract text and metadata
- Summarize uploaded content
- Ask questions in a chatbot UI
- Surface relevant timestamps for audio/video
- Jump playback to the answer timestamp

## Stack

- **Backend:** FastAPI, SQLAlchemy, SQLite/PostgreSQL, Gemini API, Whisper-compatible transcription
- **Frontend:** Angular
- **Infra:** Docker, Docker Compose, GitHub Actions

## Local setup

### Backend

1. `cd backend`
2. `python -m pip install -r requirements.txt`
3. `uvicorn app.main:app --reload`

The API docs are available at `/docs`.


### Frontend

1. `cd frontend`
2. `npm install`
3. `npm start`

## Docker Compose

Run the full stack with PostgreSQL and Redis:

1. `docker compose up --build`
2. Open the frontend on `http://localhost:4200`
3. Open the backend API on `http://localhost:8000`

## API overview

- `GET /api/health`
- `POST /api/documents/upload`
- `GET /api/documents`
- `GET /api/documents/{document_id}`
- `POST /api/documents/{document_id}/summary`
- `POST /api/documents/{document_id}/chat`
- `POST /api/documents/{document_id}/chat/stream`
- `GET /api/documents/{document_id}/timestamps?query=...`
- `GET /api/documents/{document_id}/media`

## Testing

Backend tests run with `pytest` from the `backend/` folder and enforce a 95% coverage floor via `pytest-cov`.

## Notes

- Set `GEMINI_API_KEY` to use the Gemini API.
- For local media transcription, install `faster-whisper` and the `ffmpeg` binary.
- The backend falls back to deterministic local summarization and QA when the Gemini key is missing.
