import api from './api';
import type { ApiResponse, CaseBriefResult } from '../types';

export async function generateCaseBrief(query: string, sessionId?: string) {
  const response = await api.post<ApiResponse<CaseBriefResult>>('/generate-case-brief', { query, session_id: sessionId });
  return response.data;
}
