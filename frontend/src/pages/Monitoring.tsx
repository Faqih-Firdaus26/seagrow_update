import { useEffect, useState } from 'react';
import {
  Chart as ChartJS, CategoryScale, LinearScale, PointElement, LineElement,
  BarElement, Title, Tooltip, Legend,
} from 'chart.js';
import { Line, Bar } from 'react-chartjs-2';
import Layout from '../components/Layout';
import { useSensorRealtime, useSensorHistory } from '../hooks/useSensorData';
import { apiControlLogs, apiCycleStatus } from '../config/api';
import type { ControlLog, SensorData, CycleStatus } from '../config/api';

ChartJS.register(
  CategoryScale, LinearScale, PointElement, LineElement, BarElement, Title, Tooltip, Legend,
);

// Ambang ideal Gracilaria sp. (sesuai README project, bukan angka dari snippet)
const THR = { phMin: 6.5, phMax: 8.5, saltMin: 15, saltMax: 45, tempMin: 22, tempMax: 32 };

const MAX_POINTS = 20;

/** Salinitas disimpan dalam ppm; 1 ppt ≈ 1000 ppm (1 g/L). */
const toPpt = (ppm: number) => ppm / 1000;

const hhmm = (iso?: string | null) => {
  if (!iso) return '';
  try {
    return new Date(iso).toLocaleTimeString('id-ID', { hour: '2-digit', minute: '2-digit' });
  } catch { return ''; }
};

function lineOptions(min: number, max: number) {
  return {
    responsive: true,
    maintainAspectRatio: true,
    scales: { y: { beginAtZero: false, suggestedMin: min, suggestedMax: max } },
  };
}

export default function Monitoring() {
  const { sensor } = useSensorRealtime();
  const history = useSensorHistory(MAX_POINTS);
  const [harvests, setHarvests] = useState<ControlLog[]>([]);
  const [cycle, setCycle] = useState<CycleStatus | null>(null);

  // Grafik "Aktivitas Panen" memakai data nyata: aksi angkat jaring (lift) yang
  // tercatat di tabel control_logs, bukan data karangan.
  useEffect(() => {
    apiControlLogs('lift', MAX_POINTS)
      .then(res => setHarvests(res.data ?? []))
      .catch(() => setHarvests([]));
  }, []);

  // Status siklus di-refresh berkala supaya umur benih & jadwal jemur ikut hidup.
  useEffect(() => {
    const load = () => apiCycleStatus().then(r => setCycle(r.data)).catch(() => setCycle(null));
    load();
    const t = setInterval(load, 30000);
    return () => clearInterval(t);
  }, []);

  // history dari hook: terbaru dulu → dibalik supaya kiri = paling lama
  const series = [...history].slice(0, MAX_POINTS).reverse();
  const labels = series.map((d: SensorData) => hhmm(d.timestamp));

  const has = sensor.hasData;
  const saltPpt = toPpt(sensor.salinity);

  const tempOk = has && sensor.tempC >= THR.tempMin && sensor.tempC <= THR.tempMax;
  const saltOk = has && saltPpt >= THR.saltMin && saltPpt <= THR.saltMax;
  const phOk   = has && sensor.pH >= THR.phMin && sensor.pH <= THR.phMax;
  const optimal = tempOk && saltOk && phOk;

  const harvestLabels = [...harvests].reverse().map(h => hhmm(h.timestamp));

  return (
    <Layout>
      <header className="mb-6 text-center md:text-left">
        <h2 className="text-4xl font-bold text-gray-800">Monitoring Sistem Budidaya</h2>
        <p className="text-lg text-gray-600">Pantau kondisi tambak Anda secara real-time.</p>
      </header>

      {/* Ringkasan siklus — umur benih & jadwal jemur berikutnya */}
      {cycle?.active && cycle.schedule && (
        <div className="bg-white border-l-4 border-teal-600 p-4 rounded-lg shadow mb-6
                        flex flex-col md:flex-row md:items-center gap-3 md:gap-8">
          <div>
            <span className="text-sm text-gray-500">Umur benih</span>
            <p className="text-2xl font-bold text-teal-700">Hari ke-{cycle.age}</p>
          </div>
          <div>
            <span className="text-sm text-gray-500">Penjemuran berikutnya</span>
            <p className="text-lg font-semibold text-gray-800">
              {cycle.nextDryingDay
                ? `Hari ke-${cycle.nextDryingDay} (${cycle.daysToNextDrying} hari lagi) — ${cycle.schedule.dryingHours} jam`
                : 'Tidak ada jadwal jemur lagi'}
            </p>
          </div>
          <div>
            <span className="text-sm text-gray-500">Panen</span>
            <p className="text-lg font-semibold text-gray-800">
              {cycle.canHarvestNow ? 'Syarat terpenuhi — akan dipanen otomatis'
                : cycle.pastHarvestWindow ? 'Lewat hari ke-45 — panen manual'
                : cycle.inHarvestWindow ? 'Menunggu parameter memenuhi'
                : `Hari ${cycle.harvestWindow?.from}–${cycle.harvestWindow?.to}`}
            </p>
          </div>
        </div>
      )}

      {/* Kartu ringkasan */}
      <div className="grid gap-6 grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 mb-6">
        <div className="bg-blue-500 text-white p-4 rounded-lg shadow-lg text-center">
          <h3 className="text-xl font-bold">{has ? `${sensor.tempC.toFixed(1)}°C` : '--°C'}</h3>
          <p className="mt-2">Suhu</p>
        </div>
        <div className="bg-green-500 text-white p-4 rounded-lg shadow-lg text-center">
          <h3 className="text-xl font-bold">{has ? `${saltPpt.toFixed(1)} ppt` : '-- ppt'}</h3>
          <p className="mt-2">Salinitas</p>
        </div>
        <div className="bg-purple-500 text-white p-4 rounded-lg shadow-lg text-center">
          <h3 className="text-xl font-bold">{has ? sensor.pH.toFixed(1) : '--'}</h3>
          <p className="mt-2">pH</p>
        </div>
        <div
          className={`${
            !has ? 'bg-gray-400' : optimal ? 'bg-teal-500' : 'bg-yellow-500'
          } text-white p-4 rounded-lg shadow-lg text-center`}
        >
          <h3 className="text-xl font-bold">
            {!has ? '--' : optimal ? 'Optimal' : 'Perlu Perhatian'}
          </h3>
          <p className="mt-2">Status Tambak</p>
        </div>
      </div>

      {!has && (
        <div className="bg-yellow-100 border-l-4 border-yellow-500 text-yellow-800 p-4 mb-6 rounded">
          <p className="font-bold">Belum ada data sensor.</p>
          <p>
            Pastikan ESP32 LoRa Gateway menyala dan Realtime Database Firebase sudah dibuat
            di Firebase Console — tanpa itu, backend tidak bisa mengirim data ke dashboard.
          </p>
        </div>
      )}

      {/* Grafik */}
      <div className="grid gap-6 grid-cols-1 md:grid-cols-2">
        <div className="bg-white p-6 rounded-lg shadow-lg hover:shadow-xl transition">
          <h3 className="text-2xl font-bold text-blue-500">Suhu</h3>
          <Line
            className="mt-4"
            options={lineOptions(20, 35)}
            data={{
              labels,
              datasets: [{
                label: 'Temperature (°C)',
                data: series.map(d => d.tempC ?? 0),
                borderColor: 'rgb(59,130,246)',
                tension: 0.4,
              }],
            }}
          />
        </div>

        <div className="bg-white p-6 rounded-lg shadow-lg hover:shadow-xl transition">
          <h3 className="text-2xl font-bold text-green-500">Salinitas</h3>
          <Line
            className="mt-4"
            options={lineOptions(10, 45)}
            data={{
              labels,
              datasets: [{
                label: 'Salinity (ppt)',
                data: series.map(d => toPpt(d.salinity ?? 0)),
                borderColor: 'rgb(34,197,94)',
                tension: 0.4,
              }],
            }}
          />
        </div>

        <div className="bg-white p-6 rounded-lg shadow-lg hover:shadow-xl transition">
          <h3 className="text-2xl font-bold text-purple-500">pH</h3>
          <Line
            className="mt-4"
            options={lineOptions(5, 9)}
            data={{
              labels,
              datasets: [{
                label: 'pH Level',
                data: series.map(d => d.pH ?? 0),
                borderColor: 'rgb(168,85,247)',
                tension: 0.4,
              }],
            }}
          />
        </div>

        <div className="bg-white p-6 rounded-lg shadow-lg hover:shadow-xl transition">
          <h3 className="text-2xl font-bold text-orange-500">Aktivitas Panen</h3>
          <Bar
            className="mt-4"
            options={{
              responsive: true,
              scales: {
                y: {
                  beginAtZero: true,
                  suggestedMax: 2,
                  ticks: { stepSize: 1, callback: (v: any) => (v === 1 ? 'Panen' : '') },
                },
              },
            }}
            data={{
              labels: harvestLabels,
              datasets: [{
                label: 'Aktivitas Panen',
                data: harvestLabels.map(() => 1),
                backgroundColor: 'rgb(249,115,22)',
              }],
            }}
          />
          {harvests.length === 0 && (
            <p className="mt-3 text-sm text-gray-500">
              Belum ada aktivitas panen. Grafik terisi setiap kali jaring diangkat dari halaman Kontrol.
            </p>
          )}
        </div>
      </div>
    </Layout>
  );
}
