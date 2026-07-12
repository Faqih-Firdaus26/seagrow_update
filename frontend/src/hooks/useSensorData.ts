import { useState, useEffect } from 'react';
import { onValue, getSensorRealtimeRef, getSensorHistoryRef } from '../config/firebase';
import type { SensorData } from '../config/api';

export interface ProcessedSensor {
  pH:         number;
  salinity:   number;   // ppm
  tempC:      number;
  tempF:      number;
  voltagePH:  number;
  voltageSal: number;
  rssi:       number;
  errorCount: number;
  loraStatus: string;
  messageId:  number;
  isOnline:   boolean;
  hasData:    boolean;
  lastUpdate: Date | null;
  raw:        SensorData | null;
}

const DEFAULT: ProcessedSensor = {
  pH: 0, salinity: 0, tempC: 0, tempF: 0,
  voltagePH: 0, voltageSal: 0, rssi: 0,
  errorCount: 0, loraStatus: 'offline', messageId: 0,
  isOnline: false, hasData: false, lastUpdate: null, raw: null,
};

/**
 * Node Firebase yang sama ditulis oleh DUA sumber dengan format berbeda:
 *
 *   backend SeaGrow      salinity = 31300  (ppm)   timestamp = "2026-07-12T10:03:25"
 *   ESP32 gateway        salinity = 31.3   (ppt)   ts        = 1783835509  (epoch detik)
 *
 * Tanpa disamakan, angka ppt dibagi 1000 lagi oleh dashboard dan grafik salinitas
 * terjun ke nol — persis gejala yang terlihat. Semua pembacaan disamakan di SINI,
 * sebelum menyentuh kartu maupun grafik, supaya sisa kode cukup mengenal satu format.
 */
export function normalize(raw: SensorData): SensorData {
  const sal = raw.salinity;

  // Air laut ~30 ppt = ~30.000 ppm. Angka di bawah 1000 mustahil sebagai ppm untuk
  // air payau (itu hampir air tawar murni), jadi aman disimpulkan satuannya ppt.
  const salPpm = sal == null ? null : (sal < 1000 ? sal * 1000 : sal);

  // Backend memakai `timestamp` ISO; gateway memakai `ts` epoch detik.
  const waktu = raw.timestamp
    ?? (raw.ts != null ? new Date(raw.ts * 1000).toISOString() : null);

  return { ...raw, salinity: salPpm, timestamp: waktu };
}

function process(input: SensorData): ProcessedSensor {
  const raw = normalize(input);
  const hasData = raw.status !== 'offline' && (
    raw.pH != null || raw.tempC != null || raw.salinity != null
  );
  const tempC = raw.tempC ?? 0;
  return {
    pH:         raw.pH         ?? 0,
    salinity:   raw.salinity   ?? 0,
    tempC,
    tempF:      raw.tempF      ?? (tempC * 9 / 5 + 32),
    voltagePH:  raw.voltagePH  ?? 0,
    voltageSal: raw.voltageSal ?? 0,
    rssi:       raw.rssi       ?? 0,
    errorCount: raw.errorCount ?? 0,
    loraStatus: raw.loraStatus ?? raw.status ?? 'offline',
    messageId:  raw.messageId  ?? 0,
    isOnline:   raw.status === 'online' || raw.loraStatus === 'online',
    hasData,
    lastUpdate: hasData ? new Date() : null,
    raw,
  };
}

/** Hook: subscribe Firebase Realtime untuk data sensor terbaru */
export function useSensorRealtime() {
  const [sensor, setSensor]       = useState<ProcessedSensor>(DEFAULT);
  const [connected, setConnected] = useState(false);

  useEffect(() => {
    const unsub = onValue(
      getSensorRealtimeRef(),
      (snap) => {
        const val = snap.val();
        if (val) {
          setSensor(process(val as SensorData));
          setConnected(true);
        } else {
          setConnected(false);
        }
      },
      () => setConnected(false),
    );
    return () => unsub();
  }, []);

  return { sensor, connected };
}

/** Hook: subscribe Firebase untuk riwayat sensor */
export function useSensorHistory(limit = 30) {
  const [history, setHistory] = useState<SensorData[]>([]);

  useEffect(() => {
    const unsub = onValue(
      getSensorHistoryRef(limit),
      (snap) => {
        const val = snap.val();
        // Riwayat yang kosong HARUS mengosongkan grafik. Kalau `if (val)` saja, data
        // lama tetap tergambar setelah Firebase dibersihkan — grafik berbohong.
        if (!val) { setHistory([]); return; }
        const arr = (Object.values(val) as SensorData[]).map(normalize);
        setHistory(arr.reverse()); // terbaru dulu
      },
    );
    return () => unsub();
  }, [limit]);

  return history;
}
