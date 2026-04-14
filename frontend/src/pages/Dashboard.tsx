import { useState, useEffect, useCallback } from 'react';
import {
  LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip,
  ResponsiveContainer, ReferenceLine,
} from 'recharts';
import { useSensorRealtime, useSensorHistory } from '../hooks/useSensorData';
import { apiNetLift, apiNetLower, apiNetStop } from '../config/api';
import { onValue, getNetCommandRef } from '../config/firebase';
import type { SensorData } from '../config/api';

// ── Threshold ideal budidaya rumput laut Gracilaria ──
const THR = { phMin: 6.5, phMax: 8.5, salMin: 15000, salMax: 45000, tempMin: 22, tempMax: 32 };

// ── Helpers ──
const fmt2 = (v: number) => v.toFixed(2);
const fmt1 = (v: number) => v.toFixed(1);
const fmtPpm = (v: number) => v >= 1000 ? `${(v / 1000).toFixed(1)} g/L` : `${v} ppm`;
const fmtTime = (iso?: string) => {
  if (!iso) return '--:--';
  try { return new Date(iso).toLocaleTimeString('id-ID', { hour: '2-digit', minute: '2-digit', second: '2-digit' }); }
  catch { return iso; }
};

// ── Sub-components ──────────────────────────────────────────────────────────

function SensorCard({ icon, label, value, unit, normal, detail }: {
  icon: string; label: string; value: string; unit: string;
  normal: boolean | null; detail?: string;
}) {
  const accent = normal === null ? '#64748b' : normal ? '#10b981' : '#ef4444';
  const bgTint = normal === null ? '#f8fafc' : normal ? '#f0fdf4' : '#fef2f2';
  return (
    <div style={{
      background: '#fff', borderRadius: 16,
      border: `1px solid ${normal === null ? '#e2e8f0' : normal ? '#bbf7d0' : '#fecaca'}`,
      padding: '22px 24px', transition: 'all 0.3s',
      boxShadow: '0 1px 4px rgba(0,0,0,0.04)',
    }}>
      <div style={{ display: 'flex', alignItems: 'center', gap: 12, marginBottom: 14 }}>
        <div style={{
          width: 44, height: 44, borderRadius: 12, display: 'flex', alignItems: 'center',
          justifyContent: 'center', fontSize: 20, background: bgTint,
        }}>{icon}</div>
        <div>
          <div style={{ color: '#64748b', fontSize: 12, fontWeight: 600,
            textTransform: 'uppercase', letterSpacing: '0.06em' }}>{label}</div>
          {detail && <div style={{ color: '#94a3b8', fontSize: 11, marginTop: 1 }}>{detail}</div>}
        </div>
      </div>
      <div style={{ display: 'flex', alignItems: 'baseline', gap: 6 }}>
        <span style={{ fontSize: 32, fontWeight: 800, color: normal === null ? '#334155' : normal ? '#1e293b' : '#dc2626',
          fontVariantNumeric: 'tabular-nums', letterSpacing: '-0.02em' }}>{value}</span>
        <span style={{ fontSize: 14, color: '#94a3b8', fontWeight: 500 }}>{unit}</span>
      </div>
      {normal !== null && (
        <div style={{ marginTop: 10, display: 'flex', alignItems: 'center', gap: 6 }}>
          <div style={{ width: 7, height: 7, borderRadius: '50%', background: accent }} />
          <span style={{ fontSize: 12, fontWeight: 600, color: accent }}>
            {normal ? 'Normal' : 'Di Luar Batas'}
          </span>
        </div>
      )}
    </div>
  );
}

function MiniChart({ data, dataKey, color, refMin, refMax }: {
  data: any[]; dataKey: string; color: string;
  refMin?: number; refMax?: number;
}) {
  return (
    <ResponsiveContainer width="100%" height={140}>
      <LineChart data={data} margin={{ top: 4, right: 4, bottom: 0, left: -20 }}>
        <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
        <XAxis dataKey="time" tick={{ fill: '#94a3b8', fontSize: 10 }} />
        <YAxis tick={{ fill: '#94a3b8', fontSize: 10 }} />
        <Tooltip
          contentStyle={{ background: '#fff', border: '1px solid #e2e8f0',
            borderRadius: 10, fontSize: 12, color: '#334155',
            boxShadow: '0 4px 12px rgba(0,0,0,0.08)' }}
          labelStyle={{ color: '#64748b' }}
        />
        {refMin !== undefined && <ReferenceLine y={refMin} stroke="#fca5a5" strokeDasharray="4 4" />}
        {refMax !== undefined && <ReferenceLine y={refMax} stroke="#fca5a5" strokeDasharray="4 4" />}
        <Line type="monotone" dataKey={dataKey} stroke={color} strokeWidth={2.5}
          dot={false} activeDot={{ r: 4, fill: color, stroke: '#fff', strokeWidth: 2 }} />
      </LineChart>
    </ResponsiveContainer>
  );
}

// ── Sidebar nav item ──
function NavItem({ icon, label, active, onClick }: {
  icon: string; label: string; active: boolean; onClick: () => void;
}) {
  return (
    <button onClick={onClick} style={{
      display: 'flex', alignItems: 'center', gap: 12, width: '100%',
      padding: '12px 16px', borderRadius: 12, border: 'none', cursor: 'pointer',
      background: active ? '#eff6ff' : 'transparent',
      color: active ? '#2563eb' : '#64748b',
      fontSize: 14, fontWeight: active ? 700 : 500,
      transition: 'all 0.2s', fontFamily: 'inherit',
      textAlign: 'left',
    }}>
      <span style={{ fontSize: 18 }}>{icon}</span>
      {label}
    </button>
  );
}

// ── Main Dashboard ──────────────────────────────────────────────────────────

export default function Dashboard({ onLogout }: { onLogout: () => void }) {
  const { sensor, connected } = useSensorRealtime();
  const history               = useSensorHistory(40);

  const [netStatus, setNetStatus]       = useState('idle');
  const [netAction, setNetAction]       = useState('');
  const [netLoading, setNetLoading]     = useState(false);
  const [toast, setToast]               = useState('');
  const [activeTab, setActiveTab]       = useState<'sensor' | 'chart' | 'control'>('sensor');
  const [liftDur, setLiftDur]           = useState(30);
  const [lowerDur, setLowerDur]         = useState(30);

  useEffect(() => {
    const unsub = onValue(getNetCommandRef(), (snap) => {
      const v = snap.val();
      if (v) { setNetStatus(v.status || 'idle'); setNetAction(v.action || ''); }
    });
    return () => unsub();
  }, []);

  const showToast = (msg: string) => {
    setToast(msg);
    setTimeout(() => setToast(''), 3500);
  };

  const handleLift = async () => {
    setNetLoading(true);
    try { await apiNetLift(liftDur); showToast(`Perintah angkat jaring (${liftDur}s) terkirim`); }
    catch (e: any) { showToast(`Gagal: ${e.message}`); }
    finally { setNetLoading(false); }
  };

  const handleLower = async () => {
    setNetLoading(true);
    try { await apiNetLower(lowerDur); showToast(`Perintah turunkan jaring (${lowerDur}s) terkirim`); }
    catch (e: any) { showToast(`Gagal: ${e.message}`); }
    finally { setNetLoading(false); }
  };

  const handleStop = async () => {
    setNetLoading(true);
    try { await apiNetStop(); showToast('Perintah STOP terkirim'); }
    catch (e: any) { showToast(`Gagal: ${e.message}`); }
    finally { setNetLoading(false); }
  };

  const chartData = history.slice(0, 30).reverse().map((d: SensorData, i) => ({
    time:     fmtTime(d.timestamp ?? undefined).slice(0, 5),
    pH:       Number((d.pH ?? 0).toFixed(2)),
    salinity: Number(((d.salinity ?? 0) / 1000).toFixed(2)),
    tempC:    Number((d.tempC ?? 0).toFixed(1)),
    rssi:     d.rssi ?? 0,
    idx: i,
  }));

  const phOk       = sensor.hasData ? (sensor.pH >= THR.phMin && sensor.pH <= THR.phMax) : null;
  const salOk      = sensor.hasData ? (sensor.salinity >= THR.salMin && sensor.salinity <= THR.salMax) : null;
  const tempOk     = sensor.hasData ? (sensor.tempC >= THR.tempMin && sensor.tempC <= THR.tempMax) : null;
  const signalOk   = sensor.hasData ? sensor.rssi > -90 : null;

  const netStatusColor =
    netStatus === 'executing' ? '#3b82f6' :
    netStatus === 'pending'   ? '#f59e0b' :
    netStatus === 'done'      ? '#10b981' :
    netStatus === 'error'     ? '#ef4444' : '#94a3b8';

  const netStatusLabel =
    netStatus === 'executing' ? `Berjalan – ${netAction === 'lift' ? 'Angkat' : 'Turun'}` :
    netStatus === 'pending'   ? 'Menunggu ESP32...' :
    netStatus === 'done'      ? 'Selesai' :
    netStatus === 'error'     ? 'Error' : 'Idle';

  return (
    <div style={{
      display: 'flex', minHeight: '100vh',
      background: '#f5f7fb',
      fontFamily: "'Inter', 'Segoe UI', sans-serif",
      color: '#1e293b',
    }}>
      <style>{`
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
        * { box-sizing: border-box; }
        ::-webkit-scrollbar { width: 5px; }
        ::-webkit-scrollbar-track { background: transparent; }
        ::-webkit-scrollbar-thumb { background: #cbd5e1; border-radius: 3px; }
        @keyframes slideIn { from{opacity:0;transform:translateY(-8px)} to{opacity:1;transform:translateY(0)} }
        @keyframes pulse { 0%,100%{opacity:1} 50%{opacity:0.4} }
        .ctrl-btn { padding: 14px 28px; border: none; border-radius: 12px; cursor: pointer;
          font-size: 14px; font-weight: 700; transition: all 0.2s; font-family: inherit; }
        .ctrl-btn:hover:not(:disabled) { transform: translateY(-1px); }
        .ctrl-btn:disabled { opacity: 0.5; cursor: not-allowed; transform: none !important; }
        .dur-input { background: #f8fafc; border: 1.5px solid #e2e8f0;
          border-radius: 10px; padding: 10px 14px; color: #1e293b; font-size: 14px;
          width: 80px; text-align: center; outline: none; font-family: inherit; }
        .dur-input:focus { border-color: #0ea5e9; box-shadow: 0 0 0 3px rgba(14,165,233,0.1); }
      `}</style>

      {/* ── Left Sidebar ── */}
      <aside style={{
        width: 240, minHeight: '100vh', background: '#fff',
        borderRight: '1px solid #e2e8f0',
        display: 'flex', flexDirection: 'column',
        padding: '24px 16px', position: 'fixed', top: 0, left: 0, bottom: 0,
        zIndex: 50,
      }}>
        {/* Logo */}
        <div style={{ display: 'flex', alignItems: 'center', gap: 12, padding: '0 4px', marginBottom: 32 }}>
          <div style={{
            width: 40, height: 40, borderRadius: 12,
            background: 'linear-gradient(135deg, #0ea5e9, #06b6d4)',
            display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 20,
            boxShadow: '0 4px 12px rgba(14,165,233,0.25)',
          }}>🌊</div>
          <div>
            <div style={{ fontWeight: 800, fontSize: 17, color: '#0f172a', letterSpacing: '-0.01em' }}>SeaGrow</div>
            <div style={{ fontSize: 11, color: '#94a3b8', marginTop: -2 }}>Monitoring</div>
          </div>
        </div>

        {/* Navigation */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: 4 }}>
          <div style={{ color: '#94a3b8', fontSize: 11, fontWeight: 600, textTransform: 'uppercase',
            letterSpacing: '0.08em', padding: '0 16px', marginBottom: 8 }}>Menu</div>
          <NavItem icon="📊" label="Sensor" active={activeTab === 'sensor'} onClick={() => setActiveTab('sensor')} />
          <NavItem icon="📈" label="Grafik" active={activeTab === 'chart'} onClick={() => setActiveTab('chart')} />
          <NavItem icon="🎮" label="Kontrol" active={activeTab === 'control'} onClick={() => setActiveTab('control')} />
        </div>

        {/* Status badges */}
        <div style={{ marginTop: 'auto', display: 'flex', flexDirection: 'column', gap: 8 }}>
          {/* Connection status */}
          <div style={{
            padding: '10px 14px', borderRadius: 10,
            background: connected ? '#f0fdf4' : '#f8fafc',
            border: `1px solid ${connected ? '#bbf7d0' : '#e2e8f0'}`,
            display: 'flex', alignItems: 'center', gap: 8, fontSize: 12, fontWeight: 600,
            color: connected ? '#16a34a' : '#94a3b8',
          }}>
            <div style={{ width: 7, height: 7, borderRadius: '50%',
              background: connected ? '#16a34a' : '#94a3b8',
              animation: connected ? 'pulse 2s infinite' : 'none',
            }} />
            {connected ? 'Terhubung' : 'Menunggu...'}
          </div>

          {/* Device */}
          <div style={{
            padding: '10px 14px', borderRadius: 10,
            background: sensor.isOnline ? '#eff6ff' : '#f8fafc',
            border: `1px solid ${sensor.isOnline ? '#bfdbfe' : '#e2e8f0'}`,
            display: 'flex', alignItems: 'center', gap: 8, fontSize: 12, fontWeight: 600,
            color: sensor.isOnline ? '#2563eb' : '#94a3b8',
          }}>
            📡 {sensor.isOnline ? 'ESP32 Online' : 'Offline'}
          </div>

          {/* Logout */}
          <button onClick={onLogout} style={{
            background: '#fef2f2', border: '1px solid #fecaca',
            color: '#dc2626', borderRadius: 10, padding: '10px 14px', cursor: 'pointer',
            fontSize: 12, fontWeight: 600, fontFamily: 'inherit',
            transition: 'all 0.2s', textAlign: 'center',
          }}>Keluar</button>
        </div>
      </aside>

      {/* ── Main Content ── */}
      <main style={{ flex: 1, marginLeft: 240, padding: '28px 32px', minHeight: '100vh' }}>

        {/* Top bar */}
        <div style={{
          display: 'flex', alignItems: 'center', justifyContent: 'space-between',
          marginBottom: 28, flexWrap: 'wrap', gap: 12,
        }}>
          <div>
            <h1 style={{ fontSize: 24, fontWeight: 800, color: '#0f172a', margin: 0 }}>
              {activeTab === 'sensor' ? 'Data Sensor' : activeTab === 'chart' ? 'Grafik Realtime' : 'Kontrol Jaring'}
            </h1>
            <p style={{ color: '#94a3b8', fontSize: 13, margin: '4px 0 0' }}>
              {activeTab === 'sensor' ? 'Monitoring parameter kualitas air secara realtime'
                : activeTab === 'chart' ? 'Visualisasi riwayat data sensor'
                : 'Kendali motor stepper jaring'}
            </p>
          </div>

          {/* Device info chips */}
          <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap' }}>
            <div style={{
              background: '#fff', border: '1px solid #e2e8f0', borderRadius: 10,
              padding: '8px 14px', fontSize: 12, fontWeight: 600, color: '#334155',
              boxShadow: '0 1px 2px rgba(0,0,0,0.04)',
            }}>
              <span style={{ color: '#94a3b8' }}>Device:</span>{' '}
              {sensor.raw?.deviceId || 'SEAGROW-T001'}
            </div>
            <div style={{
              background: '#fff', border: '1px solid #e2e8f0', borderRadius: 10,
              padding: '8px 14px', fontSize: 12, fontWeight: 600, color: '#334155',
              boxShadow: '0 1px 2px rgba(0,0,0,0.04)',
            }}>
              <span style={{ color: '#94a3b8' }}>Update:</span>{' '}
              {sensor.lastUpdate ? sensor.lastUpdate.toLocaleTimeString('id-ID') : '––'}
            </div>
            <div style={{
              background: '#fff', border: `1px solid ${netStatusColor}40`, borderRadius: 10,
              padding: '8px 14px', fontSize: 12, fontWeight: 700, color: netStatusColor,
              boxShadow: '0 1px 2px rgba(0,0,0,0.04)',
              display: 'flex', alignItems: 'center', gap: 6,
            }}>
              <div style={{ width: 6, height: 6, borderRadius: '50%', background: netStatusColor,
                animation: netStatus === 'executing' ? 'pulse 1s infinite' : 'none' }} />
              Stepper: {netStatusLabel}
            </div>
          </div>
        </div>

        {/* ── Tab: Sensor ── */}
        {activeTab === 'sensor' && (
          <div style={{ animation: 'slideIn 0.3s ease' }}>
            {!sensor.hasData && (
              <div style={{
                textAlign: 'center', padding: '60px 20px',
                background: '#fff', borderRadius: 16,
                border: '1px solid #e2e8f0', marginBottom: 24,
                boxShadow: '0 1px 4px rgba(0,0,0,0.04)',
              }}>
                <div style={{ fontSize: 48, marginBottom: 12 }}>📡</div>
                <div style={{ color: '#475569', fontWeight: 600 }}>
                  Menunggu data dari ESP32 LoRa Gateway...
                </div>
                <div style={{ color: '#94a3b8', fontSize: 13, marginTop: 6 }}>
                  Pastikan Arduino gateway sudah menyala dan terhubung ke WiFi
                </div>
              </div>
            )}

            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(240px, 1fr))', gap: 16 }}>
              <SensorCard icon="🧪" label="pH Air" value={sensor.hasData ? fmt2(sensor.pH) : '–.––'}
                unit="" normal={phOk}
                detail={`Ideal: ${THR.phMin} – ${THR.phMax}`} />
              <SensorCard icon="🌊" label="Salinitas" value={sensor.hasData ? fmtPpm(sensor.salinity) : '–'}
                unit="" normal={salOk}
                detail={`Ideal: ${THR.salMin/1000}–${THR.salMax/1000} g/L`} />
              <SensorCard icon="🌡️" label="Suhu Air" value={sensor.hasData ? fmt1(sensor.tempC) : '–.–'}
                unit="°C" normal={tempOk}
                detail={`Ideal: ${THR.tempMin}–${THR.tempMax}°C`} />
              <SensorCard icon="📡" label="Sinyal LoRa" value={sensor.hasData ? `${sensor.rssi}` : '–'}
                unit="dBm" normal={signalOk}
                detail={sensor.rssi < -90 ? 'Lemah' : sensor.rssi < -70 ? 'Sedang' : 'Kuat'} />
              <SensorCard icon="⚡" label="Voltase pH" value={sensor.hasData ? sensor.voltagePH.toFixed(3) : '–.–––'}
                unit="V" normal={null} />
              <SensorCard icon="⚡" label="Voltase Sal." value={sensor.hasData ? sensor.voltageSal.toFixed(3) : '–.–––'}
                unit="V" normal={null} />
              {sensor.hasData && (
                <SensorCard icon="🌡️" label="Suhu (°F)" value={fmt1(sensor.tempF)}
                  unit="°F" normal={null} />
              )}
            </div>

            {/* Quick summary */}
            {sensor.hasData && (
              <div style={{
                marginTop: 20, padding: '16px 20px', borderRadius: 14,
                background: '#fff', border: '1px solid #e2e8f0',
                display: 'flex', gap: 16, flexWrap: 'wrap', alignItems: 'center',
                boxShadow: '0 1px 4px rgba(0,0,0,0.04)',
              }}>
                <span style={{ color: '#64748b', fontSize: 13, fontWeight: 600 }}>Kondisi Air:</span>
                {[
                  { label: 'pH', ok: phOk },
                  { label: 'Salinitas', ok: salOk },
                  { label: 'Suhu', ok: tempOk },
                ].map(({ label, ok }) => (
                  <span key={label} style={{
                    padding: '4px 12px', borderRadius: 8, fontSize: 12, fontWeight: 600,
                    background: ok ? '#f0fdf4' : '#fef2f2',
                    color: ok ? '#16a34a' : '#dc2626',
                    border: `1px solid ${ok ? '#bbf7d0' : '#fecaca'}`,
                  }}>{label}: {ok ? '✓ Normal' : '⚠ Periksa'}</span>
                ))}
              </div>
            )}
          </div>
        )}

        {/* ── Tab: Grafik ── */}
        {activeTab === 'chart' && (
          <div style={{ animation: 'slideIn 0.3s ease' }}>
            {chartData.length < 2 ? (
              <div style={{ textAlign: 'center', padding: '60px 20px',
                background: '#fff', borderRadius: 16,
                border: '1px solid #e2e8f0',
                boxShadow: '0 1px 4px rgba(0,0,0,0.04)',
              }}>
                <div style={{ fontSize: 40, marginBottom: 12 }}>📈</div>
                <div style={{ color: '#475569', fontWeight: 600 }}>Belum cukup data untuk grafik</div>
                <div style={{ color: '#94a3b8', fontSize: 13, marginTop: 6 }}>
                  Butuh minimal 2 titik data dari ESP32
                </div>
              </div>
            ) : (
              <div style={{ display: 'grid', gap: 16, gridTemplateColumns: 'repeat(auto-fill, minmax(460px, 1fr))' }}>
                {[
                  { title: '🧪 pH Air', key: 'pH', color: '#0ea5e9',
                    refMin: THR.phMin, refMax: THR.phMax },
                  { title: '🌊 Salinitas (g/L)', key: 'salinity', color: '#8b5cf6',
                    refMin: THR.salMin / 1000, refMax: THR.salMax / 1000 },
                  { title: '🌡️ Suhu Air (°C)', key: 'tempC', color: '#f59e0b',
                    refMin: THR.tempMin, refMax: THR.tempMax },
                  { title: '📡 RSSI LoRa (dBm)', key: 'rssi', color: '#10b981' },
                ].map(({ title, key, color, refMin, refMax }) => (
                  <div key={key} style={{
                    background: '#fff', borderRadius: 16,
                    border: '1px solid #e2e8f0', padding: '22px 24px',
                    boxShadow: '0 1px 4px rgba(0,0,0,0.04)',
                  }}>
                    <div style={{ fontWeight: 700, fontSize: 14, marginBottom: 16,
                      color: '#334155' }}>{title}</div>
                    <MiniChart data={chartData} dataKey={key} color={color}
                      refMin={refMin} refMax={refMax} />
                    {(refMin !== undefined) && (
                      <div style={{ marginTop: 10, fontSize: 11, color: '#f87171', fontWeight: 500 }}>
                        Batas ideal: {refMin} – {refMax}
                      </div>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {/* ── Tab: Kontrol ── */}
        {activeTab === 'control' && (
          <div style={{ animation: 'slideIn 0.3s ease' }}>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(320px, 1fr))', gap: 20 }}>

              {/* Harvest / Lift */}
              <div style={{
                background: '#fff', borderRadius: 16,
                border: '1px solid #bbf7d0', padding: '24px',
                boxShadow: '0 1px 4px rgba(0,0,0,0.04)',
              }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: 12, marginBottom: 20 }}>
                  <div style={{ width: 48, height: 48, borderRadius: 14,
                    background: '#f0fdf4', display: 'flex', alignItems: 'center',
                    justifyContent: 'center', fontSize: 24 }}>🌿</div>
                  <div>
                    <div style={{ fontWeight: 800, fontSize: 16, color: '#0f172a' }}>Panen Manual</div>
                    <div style={{ color: '#94a3b8', fontSize: 12 }}>
                      Angkat jaring untuk panen
                    </div>
                  </div>
                </div>
                <div style={{ display: 'flex', alignItems: 'center', gap: 10, marginBottom: 16 }}>
                  <span style={{ color: '#64748b', fontSize: 13 }}>Durasi:</span>
                  <input type="number" className="dur-input" value={liftDur} min={1} max={600}
                    onChange={e => setLiftDur(Number(e.target.value))} />
                  <span style={{ color: '#94a3b8', fontSize: 13 }}>detik</span>
                </div>
                <button className="ctrl-btn" disabled={netLoading} onClick={handleLift} style={{
                  width: '100%', background: 'linear-gradient(135deg, #16a34a, #22c55e)',
                  color: 'white', boxShadow: '0 4px 16px rgba(22,163,74,0.25)',
                }}>
                  🔼 Angkat Jaring ({liftDur}s)
                </button>
              </div>

              {/* Lower net */}
              <div style={{
                background: '#fff', borderRadius: 16,
                border: '1px solid #bfdbfe', padding: '24px',
                boxShadow: '0 1px 4px rgba(0,0,0,0.04)',
              }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: 12, marginBottom: 20 }}>
                  <div style={{ width: 48, height: 48, borderRadius: 14,
                    background: '#eff6ff', display: 'flex', alignItems: 'center',
                    justifyContent: 'center', fontSize: 24 }}>⚓</div>
                  <div>
                    <div style={{ fontWeight: 800, fontSize: 16, color: '#0f172a' }}>Turunkan Jaring</div>
                    <div style={{ color: '#94a3b8', fontSize: 12 }}>
                      Turunkan jaring ke dalam air
                    </div>
                  </div>
                </div>
                <div style={{ display: 'flex', alignItems: 'center', gap: 10, marginBottom: 16 }}>
                  <span style={{ color: '#64748b', fontSize: 13 }}>Durasi:</span>
                  <input type="number" className="dur-input" value={lowerDur} min={1} max={600}
                    onChange={e => setLowerDur(Number(e.target.value))} />
                  <span style={{ color: '#94a3b8', fontSize: 13 }}>detik</span>
                </div>
                <button className="ctrl-btn" disabled={netLoading} onClick={handleLower} style={{
                  width: '100%', background: 'linear-gradient(135deg, #2563eb, #3b82f6)',
                  color: 'white', boxShadow: '0 4px 16px rgba(37,99,235,0.25)',
                }}>
                  🔽 Turunkan Jaring ({lowerDur}s)
                </button>
              </div>

              {/* Emergency Stop */}
              <div style={{
                background: '#fff', borderRadius: 16,
                border: '1px solid #fecaca', padding: '24px',
                boxShadow: '0 1px 4px rgba(0,0,0,0.04)',
              }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: 12, marginBottom: 20 }}>
                  <div style={{ width: 48, height: 48, borderRadius: 14,
                    background: '#fef2f2', display: 'flex', alignItems: 'center',
                    justifyContent: 'center', fontSize: 24 }}>🛑</div>
                  <div>
                    <div style={{ fontWeight: 800, fontSize: 16, color: '#0f172a' }}>Emergency Stop</div>
                    <div style={{ color: '#94a3b8', fontSize: 12 }}>
                      Hentikan stepper motor segera
                    </div>
                  </div>
                </div>
                <div style={{
                  background: '#fef2f2', border: '1px solid #fecaca',
                  borderRadius: 10, padding: '10px 14px', marginBottom: 16, fontSize: 12,
                  color: '#dc2626', fontWeight: 500,
                }}>
                  ⚠️ Tekan hanya dalam keadaan darurat
                </div>
                <button className="ctrl-btn" disabled={netLoading} onClick={handleStop} style={{
                  width: '100%', background: '#fef2f2',
                  color: '#dc2626', border: '1.5px solid #fecaca',
                  boxShadow: '0 2px 8px rgba(220,38,38,0.1)',
                }}>
                  🛑 STOP Stepper Motor
                </button>
              </div>

              {/* Stepper status live */}
              <div style={{
                background: '#fff', borderRadius: 16,
                border: '1px solid #e2e8f0', padding: '24px',
                boxShadow: '0 1px 4px rgba(0,0,0,0.04)',
              }}>
                <div style={{ fontWeight: 700, fontSize: 12, marginBottom: 16,
                  color: '#94a3b8', textTransform: 'uppercase',
                  letterSpacing: '0.08em' }}>Status Stepper (Realtime)</div>
                <div style={{ display: 'flex', alignItems: 'center', gap: 14 }}>
                  <div style={{
                    width: 56, height: 56, borderRadius: 16, display: 'flex',
                    alignItems: 'center', justifyContent: 'center',
                    background: `${netStatusColor}15`,
                    border: `2px solid ${netStatusColor}35`,
                    fontSize: 26,
                  }}>
                    {netStatus === 'executing' ? '⚙️' :
                     netStatus === 'done'      ? '✅' :
                     netStatus === 'error'     ? '❌' :
                     netStatus === 'pending'   ? '⏳' : '💤'}
                  </div>
                  <div>
                    <div style={{ fontWeight: 800, fontSize: 18, color: netStatusColor }}>
                      {netStatus.toUpperCase()}
                    </div>
                    <div style={{ color: '#64748b', fontSize: 13, marginTop: 3 }}>
                      {netStatusLabel}
                    </div>
                  </div>
                </div>
                <div style={{ marginTop: 16, fontSize: 12, color: '#94a3b8' }}>
                  Status diperbarui otomatis via Firebase Realtime Database.
                </div>
              </div>
            </div>
          </div>
        )}
      </main>

      {/* ── Toast Notification ── */}
      {toast && (
        <div style={{
          position: 'fixed', bottom: 28, right: 28, zIndex: 100,
          background: '#fff', border: '1px solid #e2e8f0',
          borderRadius: 14, padding: '14px 20px', fontSize: 14, fontWeight: 600,
          color: '#334155', boxShadow: '0 8px 32px rgba(0,0,0,0.1)',
          animation: 'slideIn 0.3s ease', maxWidth: 360,
        }}>
          {toast}
        </div>
      )}
    </div>
  );
}
