import { useCallback, useEffect, useMemo, useState } from 'react';
import Swal from 'sweetalert2';
import Layout from '../components/Layout';
import {
  apiCycleStatus, apiSetSchedule, apiUpdateSettings, apiResetSchedule,
} from '../config/api';
import type { CycleStatus } from '../config/api';

const ROWS_PER_PAGE = 10;

type Row = { day: number; date: string; label: string; tone: string };

/**
 * Membangun tabel siklus dari tanggal tebar.
 * Hari penjemuran = kelipatan intervalDays. Jendela panen = hari 30–45.
 */
function buildRows(status: CycleStatus): Row[] {
  const sch = status.schedule!;
  const start = new Date(`${sch.startDate}T00:00:00`);
  const to = status.harvestWindow?.to ?? 45;
  const from = status.harvestWindow?.from ?? 30;
  const age = status.age ?? 0;
  const dried = new Set((status.dryingHistory ?? []).map(d => d.dayIndex));

  return Array.from({ length: to }, (_, i) => {
    const day = i + 1;
    const d = new Date(start);
    d.setDate(start.getDate() + i);

    let label = 'Tumbuh', tone = 'bg-gray-100 text-gray-700';

    if (dried.has(day)) {
      label = 'Sudah dijemur';
      tone = 'bg-teal-100 text-teal-800';
    } else if (day % sch.intervalDays === 0) {
      // Tonggak jemur yang sudah lewat tapi tidak pernah dijalankan (backend mati
      // terlalu lama) tidak akan dikejar lagi — jangan tampilkan seolah masih akan
      // terjadi.
      const terlewat = day < age;
      label = terlewat ? 'Terlewat' : 'Jadwal jemur';
      tone  = terlewat ? 'bg-red-100 text-red-700' : 'bg-yellow-100 text-yellow-800';
    }

    if (day >= from && !dried.has(day)) {
      label = day === to ? 'Batas akhir panen' : 'Bisa panen';
      tone = 'bg-green-100 text-green-800';
    }
    return { day, date: d.toLocaleDateString('id-ID'), label, tone };
  });
}

const ok  = (title: string, text: string) =>
  Swal.fire({ title, text, icon: 'success', confirmButtonColor: '#0d9488' });
const bad = (text: string) =>
  Swal.fire({ title: 'Gagal', text, icon: 'error', confirmButtonColor: '#0d9488' });

export default function InputSchedule() {
  const [status, setStatus] = useState<CycleStatus | null>(null);
  const [now, setNow] = useState(new Date());
  const [page, setPage] = useState(1);
  const [busy, setBusy] = useState(false);

  // Form mulai siklus
  const [startDate, setStartDate] = useState('');
  const [dryingHours, setDryingHours] = useState(5);
  const [motorSec, setMotorSec] = useState(25);

  const refresh = useCallback(async () => {
    try {
      const res = await apiCycleStatus();
      setStatus(res.data);
      if (res.data.active && res.data.schedule) {
        setDryingHours(res.data.schedule.dryingHours);
        setMotorSec(res.data.schedule.motorSec);
      }
    } catch {
      setStatus(null);
    }
  }, []);

  useEffect(() => { refresh(); }, [refresh]);
  useEffect(() => {
    const t = setInterval(() => setNow(new Date()), 1000);
    return () => clearInterval(t);
  }, []);

  const rows = useMemo(
    () => (status?.active && status.schedule ? buildRows(status) : []),
    [status],
  );
  const totalPages = Math.max(1, Math.ceil(rows.length / ROWS_PER_PAGE));
  const pageRows = rows.slice((page - 1) * ROWS_PER_PAGE, page * ROWS_PER_PAGE);

  const run = async (fn: () => Promise<unknown>, title: string, text: string) => {
    setBusy(true);
    try {
      await fn();
      await refresh();
      ok(title, text);
    } catch (e: any) {
      bad(e instanceof TypeError
        ? 'Tidak bisa menghubungi server. Pastikan backend berjalan di port 5001.'
        : e?.message || 'Terjadi kesalahan.');
    } finally {
      setBusy(false);
    }
  };

  const startCycle = (e: React.FormEvent) => {
    e.preventDefault();
    if (!startDate) return;
    run(
      () => apiSetSchedule({ startDate, dryingHours, motorSec }),
      'Siklus dimulai',
      'Sistem akan menjemur otomatis tiap 10 hari.',
    );
    setPage(1);
  };

  const reset = async () => {
    const r = await Swal.fire({
      title: 'Reset siklus?',
      text: 'Jadwal dan riwayat penjemuran akan dihapus.',
      icon: 'warning',
      showCancelButton: true,
      confirmButtonText: 'Ya, reset',
      cancelButtonText: 'Batal',
      confirmButtonColor: '#dc2626',
    });
    if (r.isConfirmed) {
      run(() => apiResetSchedule(), 'Direset', 'Siklus dihapus.');
      setStartDate('');
      setPage(1);
    }
  };

  const active = status?.active && status.schedule;

  return (
    <Layout>
      <header className="mb-6 text-center md:text-left">
        <h2 className="text-4xl font-bold text-teal-600">Jadwal Penyemaian dan Panen</h2>
        <p className="text-lg text-gray-700">
          Sistem menjemur jaring otomatis tiap {status?.schedule?.intervalDays ?? 10} hari,
          dan memanen otomatis di hari 30–45 bila parameter air memenuhi.
        </p>
        <div className="mt-3 text-teal-600 text-xl font-semibold">
          Waktu Saat Ini: {now.toLocaleTimeString('id-ID', {
            hour: '2-digit', minute: '2-digit', second: '2-digit',
          })}
        </div>
      </header>

      {!active ? (
        /* ── Belum ada siklus: form mulai ── */
        <div className="bg-white p-6 rounded-lg shadow-lg max-w-lg mx-auto">
          <h3 className="text-xl font-bold text-teal-600 mb-4">Mulai Siklus Baru</h3>
          <form onSubmit={startCycle} className="space-y-4">
            <div>
              <label htmlFor="startDate" className="block text-lg font-semibold text-gray-700">
                Tanggal Tebar Benih
              </label>
              <input
                id="startDate" type="date" required value={startDate}
                onChange={e => setStartDate(e.target.value)}
                className="mt-2 w-full p-3 border rounded-lg focus:outline-none focus:ring-2 focus:ring-teal-500"
              />
            </div>

            <div className="grid grid-cols-2 gap-4">
              <div>
                <label htmlFor="dry" className="block text-sm font-semibold text-gray-700">
                  Durasi Penjemuran (jam)
                </label>
                <input
                  id="dry" type="number" min={1} max={10} required value={dryingHours}
                  onChange={e => setDryingHours(Number(e.target.value))}
                  className="mt-2 w-full p-3 border rounded-lg focus:outline-none focus:ring-2 focus:ring-teal-500"
                />
                <p className="mt-1 text-xs text-gray-500">
                  Lama jaring berada di atas air (1–10 jam).
                </p>
              </div>
              <div>
                <label htmlFor="motor" className="block text-sm font-semibold text-gray-700">
                  Durasi Putar Motor (detik)
                </label>
                <input
                  id="motor" type="number" min={20} max={30} required value={motorSec}
                  onChange={e => setMotorSec(Number(e.target.value))}
                  className="mt-2 w-full p-3 border rounded-lg focus:outline-none focus:ring-2 focus:ring-teal-500"
                />
                <p className="mt-1 text-xs text-gray-500">
                  Lama stepper berputar untuk mengangkat (20–30 detik).
                </p>
              </div>
            </div>

            <button
              type="submit" disabled={busy}
              className="w-full py-3 bg-teal-600 text-white rounded-lg hover:bg-teal-700 transition disabled:opacity-60"
            >
              {busy ? 'Menyimpan…' : 'Mulai Siklus'}
            </button>
          </form>
        </div>
      ) : (
        <>
          {/* ── Ringkasan siklus ── */}
          <div className="grid gap-6 grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 mb-6">
            <div className="bg-teal-600 text-white p-4 rounded-lg shadow-lg text-center">
              <h3 className="text-3xl font-bold">Hari {status!.age}</h3>
              <p className="mt-2">Umur Benih</p>
            </div>
            <div className="bg-blue-500 text-white p-4 rounded-lg shadow-lg text-center">
              <h3 className="text-3xl font-bold">
                {status!.nextDryingDay ? `${status!.daysToNextDrying}` : '—'}
              </h3>
              <p className="mt-2">
                {status!.nextDryingDay
                  ? `Hari lagi → jemur (hari ke-${status!.nextDryingDay})`
                  : 'Tidak ada jadwal jemur lagi'}
              </p>
            </div>
            <div className="bg-purple-500 text-white p-4 rounded-lg shadow-lg text-center">
              <h3 className="text-3xl font-bold">{status!.schedule!.dryingHours} jam</h3>
              <p className="mt-2">Durasi Penjemuran</p>
            </div>
            <div
              className={`${
                status!.canHarvestNow ? 'bg-green-600'
                : status!.pastHarvestWindow ? 'bg-red-500'
                : status!.inHarvestWindow ? 'bg-yellow-500' : 'bg-gray-400'
              } text-white p-4 rounded-lg shadow-lg text-center`}
            >
              <h3 className="text-xl font-bold">
                {status!.canHarvestNow ? 'Siap Panen'
                  : status!.pastHarvestWindow ? 'Lewat Batas'
                  : status!.inHarvestWindow ? 'Menunggu Parameter' : 'Belum Waktunya'}
              </h3>
              <p className="mt-2">
                Panen hari {status!.harvestWindow!.from}–{status!.harvestWindow!.to}
              </p>
            </div>
          </div>

          {/* ── Kenapa belum panen? ── */}
          {status!.inHarvestWindow && !status!.canHarvestNow && (
            <div className="bg-yellow-100 border-l-4 border-yellow-500 text-yellow-800 p-4 mb-6 rounded">
              <p className="font-bold">Sudah masuk jendela panen, tapi belum dipanen otomatis.</p>
              <p>{status!.parameters?.reason}</p>
              <ul className="mt-2 text-sm">
                {Object.entries(status!.parameters?.detail ?? {}).map(([k, v]) => v && (
                  <li key={k}>
                    {k === 'ph' ? 'pH' : k === 'temp' ? 'Suhu' : 'Salinitas'}:{' '}
                    <b>{v.value ?? '—'}</b> (ideal {v.min}–{v.max}) {v.ok ? '✓' : '✗'}
                  </li>
                ))}
              </ul>
            </div>
          )}

          {status!.pastHarvestWindow && (
            <div className="bg-red-100 border-l-4 border-red-500 text-red-800 p-4 mb-6 rounded">
              <p className="font-bold">Sudah lewat hari ke-{status!.harvestWindow!.to}.</p>
              <p>
                Parameter air tidak pernah memenuhi ambang, jadi sistem tidak memanen
                otomatis. Panen manual lewat tombol <b>Panen Sekarang</b> di halaman Kontrol.
              </p>
            </div>
          )}

          {/* ── Setelan ──
              Aksi manual (Jemur/Panen Sekarang) sengaja TIDAK di sini — semua yang
              menggerakkan motor dikumpulkan di halaman Kontrol. Halaman ini murni
              soal data siklus: tanggal tebar, setelan, kalender, riwayat. */}
          <div className="bg-white p-6 rounded-lg shadow-lg mb-6">
            <h3 className="text-xl font-bold text-teal-600 mb-4">Setelan Siklus</h3>
            <div className="grid grid-cols-1 md:grid-cols-4 gap-4 items-end">
              <div>
                <label className="block text-sm font-semibold text-gray-700">
                  Durasi Penjemuran (jam)
                </label>
                <input
                  type="number" min={1} max={10} value={dryingHours}
                  onChange={e => setDryingHours(Number(e.target.value))}
                  className="mt-2 w-full p-3 border rounded-lg focus:outline-none focus:ring-2 focus:ring-teal-500"
                />
              </div>
              <div>
                <label className="block text-sm font-semibold text-gray-700">
                  Durasi Putar Motor (detik)
                </label>
                <input
                  type="number" min={20} max={30} value={motorSec}
                  onChange={e => setMotorSec(Number(e.target.value))}
                  className="mt-2 w-full p-3 border rounded-lg focus:outline-none focus:ring-2 focus:ring-teal-500"
                />
              </div>
              <button
                onClick={() => run(
                  () => apiUpdateSettings({ dryingHours, motorSec }),
                  'Tersimpan', 'Setelan siklus diperbarui.',
                )}
                disabled={busy}
                className="py-3 px-6 bg-gray-700 text-white rounded-lg hover:bg-gray-800 transition disabled:opacity-60"
              >
                Simpan Setelan
              </button>
              <button
                onClick={reset}
                disabled={busy}
                className="py-3 px-6 bg-red-500 text-white rounded-lg hover:bg-red-600 transition disabled:opacity-60"
              >
                Reset Siklus
              </button>
            </div>
            <p className="mt-3 text-sm text-gray-500">
              Perlu menjemur atau memanen sekarang? Tombolnya ada di halaman <b>Kontrol</b>.
            </p>
          </div>

          {/* ── Tabel siklus ── */}
          <div className="bg-white p-6 rounded-lg shadow-lg">
            <h3 className="text-xl font-bold text-teal-600 mb-4">
              Kalender Siklus (mulai {new Date(`${status!.schedule!.startDate}T00:00:00`)
                .toLocaleDateString('id-ID')})
            </h3>

            <div className="overflow-x-auto">
              <table className="min-w-full table-auto border-collapse border border-gray-300">
                <thead className="bg-teal-600 text-white">
                  <tr>
                    <th className="border px-4 py-2">Hari</th>
                    <th className="border px-4 py-2">Tanggal</th>
                    <th className="border px-4 py-2">Status</th>
                  </tr>
                </thead>
                <tbody>
                  {pageRows.map(r => (
                    <tr key={r.day} className={r.day === status!.age ? 'bg-teal-50 font-semibold' : ''}>
                      <td className="border px-4 py-2 text-center">
                        Hari-{r.day}{r.day === status!.age && ' (hari ini)'}
                      </td>
                      <td className="border px-4 py-2 text-center">{r.date}</td>
                      <td className="border px-4 py-2 text-center">
                        <span className={`px-2 py-1 rounded-full text-sm ${r.tone}`}>{r.label}</span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <div className="mt-4 flex justify-between items-center">
              <button
                onClick={() => setPage(p => Math.max(1, p - 1))} disabled={page === 1}
                className="px-4 py-2 bg-gray-300 text-gray-700 rounded-lg hover:bg-gray-400 disabled:opacity-50"
              >
                Sebelumnya
              </button>
              <p className="text-teal-600 font-semibold">Halaman {page} / {totalPages}</p>
              <button
                onClick={() => setPage(p => Math.min(totalPages, p + 1))} disabled={page >= totalPages}
                className="px-4 py-2 bg-gray-300 text-gray-700 rounded-lg hover:bg-gray-400 disabled:opacity-50"
              >
                Berikutnya
              </button>
            </div>
          </div>

          {/* ── Riwayat penjemuran ── */}
          {(status!.dryingHistory?.length ?? 0) > 0 && (
            <div className="mt-6 bg-white p-6 rounded-lg shadow-lg">
              <h3 className="text-xl font-bold text-teal-600 mb-4">Riwayat Penjemuran</h3>
              <div className="overflow-x-auto">
                <table className="min-w-full table-auto border-collapse border border-gray-300">
                  <thead className="bg-teal-600 text-white">
                    <tr>
                      <th className="border px-4 py-2">Hari ke-</th>
                      <th className="border px-4 py-2">Waktu</th>
                      <th className="border px-4 py-2">Durasi</th>
                      <th className="border px-4 py-2">Dipicu oleh</th>
                    </tr>
                  </thead>
                  <tbody>
                    {status!.dryingHistory!.map(d => (
                      <tr key={d.id}>
                        <td className="border px-4 py-2 text-center">{d.dayIndex}</td>
                        <td className="border px-4 py-2 text-center">
                          {d.startedAt ? new Date(d.startedAt).toLocaleString('id-ID') : '—'}
                        </td>
                        <td className="border px-4 py-2 text-center">{d.dryingHours} jam</td>
                        <td className="border px-4 py-2 text-center">
                          <span className={`px-2 py-1 rounded-full text-sm ${
                            d.triggeredBy === 'auto'
                              ? 'bg-blue-100 text-blue-800'
                              : 'bg-gray-100 text-gray-700'
                          }`}>
                            {d.triggeredBy === 'auto' ? 'Otomatis' : d.triggeredBy}
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </>
      )}
    </Layout>
  );
}
