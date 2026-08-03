import api from './api';
import type { ApiResponse, DocumentSummary, UploadResult } from '../types';

export async function uploadDocument(file: File, title?: string) {
  const formData = new FormData();
  formData.append('file', file);
  if (title) {
    formData.append('title', title);
  }

  const response = await api.post<ApiResponse<UploadResult>>('/upload', formData, {
    headers: {
      'Content-Type': 'multipart/form-data',
    },
  });
  return response.data;
}

export async function summarizeDocument(documentId: number) {
  const response = await api.post<ApiResponse<DocumentSummary>>('/summarize', { document_id: documentId });
  return response.data;
}
