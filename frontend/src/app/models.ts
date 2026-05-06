export interface DocumentChunk {
  id: string;
  chunk_index: number;
  text: string;
  start_seconds?: number | null;
  end_seconds?: number | null;
  score?: number | null;
}

export interface DocumentRecord {
  id: string;
  filename: string;
  content_type: string;
  document_type: string;
  storage_path: string;
  extracted_text: string;
  summary?: string | null;
  status: string;
  created_at: string;
  updated_at: string;
  chunks: DocumentChunk[];
}

export interface UploadResponse {
  document: DocumentRecord;
}

export interface TimestampMatch {
  chunk_index: number;
  start_seconds?: number | null;
  end_seconds?: number | null;
  text: string;
  score?: number | null;
}

export interface ChatResponse {
  document_id: string;
  question: string;
  answer: string;
  summary?: string | null;
  matches: TimestampMatch[];
  media_url?: string | null;
}

export interface TimestampResponse {
  document_id: string;
  query: string;
  matches: TimestampMatch[];
}

export interface SummaryResponse {
  document_id: string;
  summary: string;
}
