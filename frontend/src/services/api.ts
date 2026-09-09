import axios from 'axios';

// The API base URL can be customized via VITE_API_URL, otherwise relative /api/v1 proxies to port 8001
const API_BASE_URL = import.meta.env.VITE_API_URL 
  ? `${import.meta.env.VITE_API_URL}/api/v1` 
  : '/api/v1';

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 5000,
  headers: {
    'Content-Type': 'application/json',
  },
});

export interface DatabaseHealthInfo {
  status: 'healthy' | 'degraded' | 'unavailable' | 'error';
  engine?: string;
  host?: string;
  port?: number;
  database?: string;
  latency_ms?: number;
  offline_verified?: boolean;
  error?: string;
}

export interface SystemHealthData {
  status: 'healthy' | 'degraded' | 'unavailable';
  timestamp: string;
  phase: string;
  application: {
    name: string;
    version: string;
    environment: string;
    offline_mode_strict: boolean;
  };
  checks: {
    api: {
      status: string;
      host: string;
      port: number;
    };
    database: DatabaseHealthInfo;
  };
}

export async function getSystemHealth(): Promise<SystemHealthData> {
  const response = await apiClient.get<SystemHealthData>('/health');
  return response.data;
}

export async function getLiveness(): Promise<{ status: string }> {
  const response = await apiClient.get<{ status: string }>('/health/liveness');
  return response.data;
}
