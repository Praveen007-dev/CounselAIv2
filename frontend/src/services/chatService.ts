import api from './api';
import type { ApiResponse, ConsultationResponse } from '../types';

export async function askLegalQuestion(query: string, sessionId?: string) {
  const response = await api.post<ApiResponse<ConsultationResponse>>('/ask', { query, session_id: sessionId });
  return response.data;
}

export async function chatWithDocument(query: string, sessionId?: string) {
  const response = await api.post<ApiResponse<ConsultationResponse>>('/chat', { query, session_id: sessionId });
  return response.data;
}
