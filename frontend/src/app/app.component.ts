import { CommonModule } from '@angular/common';
import { Component, ElementRef, ViewChild } from '@angular/core';
import { FormsModule } from '@angular/forms';

import { ApiService } from './services/api.service';
import { DocumentRecord, TimestampMatch } from './models';

type ChatEntry = { role: 'user' | 'assistant'; text: string };

@Component({
  selector: 'app-root',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './app.component.html',
  styleUrls: ['./app.component.css'],
})
export class AppComponent {
  @ViewChild('mediaPlayer') mediaPlayer?: ElementRef<HTMLMediaElement>;

  documents: DocumentRecord[] = [];
  selectedDocument: DocumentRecord | null = null;
  selectedFile: File | null = null;
  chatHistory: ChatEntry[] = [];
  timestampMatches: TimestampMatch[] = [];
  question = '';
  timestampQuery = '';
  uploadMessage = '';
  summaryMessage = '';
  errorMessage = '';
  isUploading = false;
  isBusy = false;

  constructor(private readonly api: ApiService) {
    this.reloadDocuments();
  }

  get selectedMediaUrl(): string | null {
    return this.selectedDocument ? this.api.mediaUrl(this.selectedDocument.id) : null;
  }

  get isMediaDocument(): boolean {
    return !!this.selectedDocument && this.hasMedia(this.selectedDocument);
  }

  onFileSelected(event: Event): void {
    const target = event.target as HTMLInputElement;
    this.selectedFile = target.files?.length ? target.files[0] : null;
    this.uploadMessage = '';
    this.errorMessage = '';
  }

  reloadDocuments(): void {
    this.api.listDocuments().subscribe({
      next: (documents) => {
        this.documents = documents;
        if (!this.selectedDocument && documents.length) {
          this.selectDocument(documents[0]);
        } else if (this.selectedDocument) {
          const refreshed = documents.find((document) => document.id === this.selectedDocument?.id);
          if (refreshed) {
            this.selectedDocument = refreshed;
          }
        }
      },
      error: () => {
        this.errorMessage = 'Could not load documents. Check the backend connection.';
      },
    });
  }

  upload(): void {
    if (!this.selectedFile) {
      this.uploadMessage = 'Choose a file first.';
      return;
    }

    this.isUploading = true;
    this.errorMessage = '';
    this.api.uploadDocument(this.selectedFile).subscribe({
      next: (response) => {
        this.uploadMessage = `Uploaded ${response.document.filename}.`;
        this.selectedDocument = response.document;
        this.documents = [response.document, ...this.documents.filter((item) => item.id !== response.document.id)];
        this.selectedFile = null;
        this.timestampMatches = response.document.chunks
          .filter((chunk) => chunk.start_seconds !== null && chunk.start_seconds !== undefined)
          .map((chunk) => ({ ...chunk }));
        this.chatHistory = [];
      },
      error: () => {
        this.errorMessage = 'Upload failed. Make sure the backend is running and the file type is supported.';
        this.isUploading = false;
      },
      complete: () => {
        this.isUploading = false;
      },
    });
  }

  selectDocument(document: DocumentRecord): void {
    this.selectedDocument = document;
    this.chatHistory = [];
    this.timestampMatches = document.chunks.filter((chunk) => chunk.start_seconds !== null && chunk.start_seconds !== undefined);
    this.summaryMessage = document.summary ?? '';
    this.errorMessage = '';
  }

  generateSummary(document: DocumentRecord): void {
    this.isBusy = true;
    this.api.summarize(document.id).subscribe({
      next: (response) => {
        this.summaryMessage = response.summary;
        const current = this.selectedDocument;
        if (current && current.id === document.id) {
          this.selectedDocument = { ...current, summary: response.summary };
        }
      },
      error: () => {
        this.errorMessage = 'Could not summarize this document.';
        this.isBusy = false;
      },
      complete: () => {
        this.isBusy = false;
      },
    });
  }

  askQuestion(document: DocumentRecord): void {
    const question = this.question.trim();
    if (!question) {
      return;
    }

    this.chatHistory = [...this.chatHistory, { role: 'user', text: question }];
    this.isBusy = true;
    this.api.chat(document.id, question).subscribe({
      next: (response) => {
        this.chatHistory = [...this.chatHistory, { role: 'assistant', text: response.answer }];
        this.summaryMessage = response.summary ?? this.summaryMessage;
        this.timestampMatches = response.matches;
        this.question = '';
      },
      error: () => {
        this.errorMessage = 'The chatbot could not answer right now.';
        this.isBusy = false;
      },
      complete: () => {
        this.isBusy = false;
      },
    });
  }

  searchTimestamps(document: DocumentRecord): void {
    const query = this.timestampQuery.trim();
    if (!query) {
      return;
    }

    this.isBusy = true;
    this.api.timestamps(document.id, query).subscribe({
      next: (response) => {
        this.timestampMatches = response.matches;
      },
      error: () => {
        this.errorMessage = 'No timestamps were found for that topic.';
        this.isBusy = false;
      },
      complete: () => {
        this.isBusy = false;
      },
    });
  }

  playMatch(match: TimestampMatch): void {
    const player = this.mediaPlayer?.nativeElement;
    if (!player || match.start_seconds == null) {
      return;
    }

    player.currentTime = Math.max(match.start_seconds, 0);
    void player.play();
  }

  formatTime(seconds?: number | null): string {
    if (seconds == null || Number.isNaN(seconds)) {
      return '--:--';
    }
    const totalSeconds = Math.max(0, Math.floor(seconds));
    const minutes = Math.floor(totalSeconds / 60)
      .toString()
      .padStart(2, '0');
    const remaining = (totalSeconds % 60).toString().padStart(2, '0');
    return `${minutes}:${remaining}`;
  }

  hasMedia(document: DocumentRecord): boolean {
    return document.content_type.startsWith('audio/') || document.content_type.startsWith('video/');
  }

  isAudio(document: DocumentRecord): boolean {
    return document.content_type.startsWith('audio/');
  }

  isVideo(document: DocumentRecord): boolean {
    return document.content_type.startsWith('video/');
  }
}
