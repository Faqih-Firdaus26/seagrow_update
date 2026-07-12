const BASE = import.meta.env.VITE_API_BASE_URL || 'http://localhost:5001';

// ─── Token helpers ────────────────────────────────────────────────────────────
export function getToken(): string | null  { return localStorage.getItem('sg_token'); }
export function setToken(t: string)        { localStorage.setItem('sg_token', t); }
export function clearToken()               { localStorage.removeItem('sg_token'); }

/**
 * Ambil username dari klaim `sub` di dalam JWT — sekadar untuk ditampilkan.
 * Ini BUKAN verifikasi: payload JWT bisa dibaca siapa saja tanpa kunci. Otorisasi
 * yang sebenarnya tetap dilakukan backend saat memverifikasi tanda tangannya.
 */
export function getUsername(): string | null {
  const t = getToken();
  if (!t) return null;
  try {
    const payload = JSON.parse(atob(t.split('.')[1]));
    return payload.sub ?? null;
  } catch {
    return null;
  }
}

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
export async function apiControlLogs(action?: string, limit = 20) {
  const q = new URLSearchParams({ limit: String(limit) });
  if (action) q.set('action', action);
  return request<{ success: boolean; data: ControlLog[] }>(`/api/control/logs?${q}`);
}

// ─── Siklus budidaya ─────────────────────────────────────────────────────────
export async function apiGetSchedule() {
  return request<{ success: boolean; data: ScheduleData | null }>('/api/schedule');
}
export async function apiSetSchedule(payload: {
  startDate: string; dryingHours?: number; motorSec?: number; intervalDays?: number;
}) {
  return request<{ success: boolean; data: ScheduleData }>(
    '/api/schedule', { method: 'POST', body: JSON.stringify(payload) }
  );
}
export async function apiUpdateSettings(payload: {
  dryingHours?: number; motorSec?: number; intervalDays?: number;
}) {
  return request<{ success: boolean; data: ScheduleData }>(
    '/api/schedule/settings', { method: 'PUT', body: JSON.stringify(payload) }
  );
}
export async function apiResetSchedule() {
  return request('/api/schedule', { method: 'DELETE' });
}
export async function apiCycleStatus() {
  return request<{ success: boolean; data: CycleStatus }>('/api/schedule/status');
}
/** Jemur manual sekarang — jaring turun sendiri setelah dryingHours (oleh ESP32). */
export async function apiDryNow() {
  return request('/api/schedule/dry', { method: 'POST', body: '{}' });
}
/** Panen manual — dipakai saat lewat hari ke-45 & parameter tak pernah memenuhi. */
export async function apiHarvestNow() {
  return request('/api/schedule/harvest', { method: 'POST', body: '{}' });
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

  // Dipakai oleh ESP32 gateway yang menulis LANGSUNG ke Firebase (tanpa lewat backend).
  // Formatnya berbeda dari backend: waktu sebagai epoch detik, dan salinitas sudah
  // dalam ppt — bukan ppm. Lihat normalisasi di hooks/useSensorData.ts.
  ts?:         number | null;
  valve?:      string;
}

export interface ControlLog {
  id:          number;
  deviceId:    string;
  action:      string;   // lift | lower | stop
  durationSec: number;
  mode:        string;
  triggeredBy: string;
  status:      string;
  timestamp:   string | null;
}

export interface ScheduleData {
  id:           number;
  startDate:    string;          // YYYY-MM-DD, tanggal tebar benih
  dryingHours:  number;          // 1–10 jam — lama jaring DIJEMUR di atas air
  motorSec:     number;          // 20–30 detik — lama MOTOR BERPUTAR (beda hal!)
  intervalDays: number;          // jemur tiap N hari (default 10)
  harvestedAt:  string | null;   // terisi saat siklus selesai
  createdAt:    string | null;
}

export interface DryingSession {
  id:          number;
  dayIndex:    number;    // umur benih saat dijemur
  dryingHours: number;
  triggeredBy: string;    // auto | <username>
  startedAt:   string | null;
}

export interface ParamCheck {
  value: number | null;
  ok:    boolean;
  min:   number;
  max:   number;
}

export interface CycleStatus {
  active: boolean;
  lastHarvestedAt?: string | null;

  schedule?:          ScheduleData;
  age?:               number;              // umur benih (hari), hari tebar = hari ke-1
  harvestWindow?:     { from: number; to: number };
  inHarvestWindow?:   boolean;
  pastHarvestWindow?: boolean;
  nextDryingDay?:     number | null;
  daysToNextDrying?:  number | null;
  canHarvestNow?:     boolean;
  dryingHistory?:     DryingSession[];

  parameters?: {
    ok: boolean;
    reason: string;
    readingAt?: string | null;
    detail: { ph?: ParamCheck; salinity?: ParamCheck; temp?: ParamCheck };
  };
  ml?: { ok: boolean; available: boolean; reason: string };
}

export interface NetStatus {
  status:   string;   // idle | pending | executing | done | error
  action?:  string;   // lift | lower | stop
  detail?:  string;
  duration?: number;
}
