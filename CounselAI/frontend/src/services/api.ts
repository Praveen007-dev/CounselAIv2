import axios from 'axios';

const api = axios.create({
  baseURL: (import.meta as ImportMeta & { env?: Record<string, string | undefined> }).env?.VITE_API_BASE_URL || 'http://127.0.0.1:8000/api',
  timeout: 60000,
});

export default api;
