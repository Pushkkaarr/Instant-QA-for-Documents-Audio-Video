import { HttpClient } from '@angular/common/http';
import { Injectable } from '@angular/core';

import { environment } from '../../environments/environment';
import {
  ChatResponse,
  DocumentRecord,
  SummaryResponse,
  TimestampResponse,
  UploadResponse,
} from '../models';

@Injectable({ providedIn: 'root' })
export class ApiService {
  private readonly baseUrl = environment.apiBaseUrl.replace(/\/$/, '');

  constructor(private readonly http: HttpClient) {}

  health() {
    return this.http.get<{ status: string }>(`${this.baseUrl}/health`);
  }

  listDocuments() {
    return this.http.get<DocumentRecord[]>(`${this.baseUrl}/documents`);
  }

  uploadDocument(file: File) {
    const formData = new FormData();
    formData.append('file', file, file.name);
    return this.http.post<UploadResponse>(`${this.baseUrl}/documents/upload`, formData);
  }

  summarize(documentId: string) {
    return this.http.post<SummaryResponse>(`${this.baseUrl}/documents/${documentId}/summary`, {});
  }

  chat(documentId: string, question: string) {
    return this.http.post<ChatResponse>(`${this.baseUrl}/documents/${documentId}/chat`, { question });
  }

  timestamps(documentId: string, query: string) {
    return this.http.get<TimestampResponse>(`${this.baseUrl}/documents/${documentId}/timestamps`, {
      params: { query },
    });
  }

  mediaUrl(documentId: string) {
    return `${this.baseUrl}/documents/${documentId}/media`;
  }
}
