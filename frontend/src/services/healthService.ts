import api from './api';
import type { HealthResponse } from '../types';

export async function checkHealth() {
  const response = await api.get<HealthResponse>('/health');
  return response.data;
}
