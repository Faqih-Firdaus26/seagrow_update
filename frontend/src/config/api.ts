const BASE = import.meta.env.VITE_API_BASE_URL || 'http://localhost:5001';

// ─── Token helpers ────────────────────────────────────────────────────────────
export function getToken(): string | null  { return localStorage.getItem('sg_token'); }
export function setToken(t: string)        { localStorage.setItem('sg_token', t); }
export function clearToken()               { localStorage.removeItem('sg_token'); }

async function request<T>(path: string, opts: RequestInit = {}): Promise<T> {
  const token = getToken();
  const headers: Record<string, string> = { 'Content-Type': 'application/json' };
  if (token) headers['Authorization'] = `Bearer ${token}`;

  const res = await fetch(`${BASE}${path}`, { ...opts, headers: { ...headers, ...(opts.headers as Record<string, string> || {}) } });
  const json = await res.json();
  if (!res.ok) throw new Error(json.message || `HTTP ${res.status}`);
  return json;
}

// ─── Auth ─────────────────────────────────────────────────────────────────────
export async function apiLogin(username: string, password: string) {
  return request<{ success: boolean; data: { token: string; username: string; role: string } }>(
    '/api/auth/login', { method: 'POST', body: JSON.stringify({ username, password }) }
  );
}

// ─── Sensor ───────────────────────────────────────────────────────────────────
export async function apiGetSensorLatest() {
  return request<{ success: boolean; data: SensorData }>('/api/sensor/latest');
}
export async function apiGetSensorHistory(limit = 50) {
  return request<{ success: boolean; data: SensorData[] }>(`/api/sensor/history?limit=${limit}`);
}

// ─── Control ─────────────────────────────────────────────────────────────────
export async function apiNetLift(durationSec = 30) {
  return request('/api/control/net/lift', { method: 'POST', body: JSON.stringify({ durationSec }) });
}
export async function apiNetLower(durationSec = 30) {
  return request('/api/control/net/lower', { method: 'POST', body: JSON.stringify({ durationSec }) });
}
export async function apiNetStop() {
  return request('/api/control/net/stop', { method: 'POST', body: '{}' });
}
export async function apiNetStatus() {
  return request<{ success: boolean; data: NetStatus }>('/api/control/net/status');
}

// ─── Types ────────────────────────────────────────────────────────────────────
export interface SensorData {
  deviceId?:   string;
  messageId?:  number;
  pH?:         number | null;
  salinity?:   number | null;
  tempC?:      number | null;
  tempF?:      number | null;
  voltagePH?:  number | null;
  voltageSal?: number | null;
  rssi?:       number | null;
  errorCount?: number;
  loraStatus?: string;
  status?:     string;
  timestamp?:  string | null;
}

export interface NetStatus {
  status:   string;   // idle | pending | executing | done | error
  action?:  string;   // lift | lower | stop
  detail?:  string;
  duration?: number;
}
