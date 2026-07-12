import { useCallback, useEffect, useState } from 'react';
import Swal from 'sweetalert2';
import Layout from '../components/Layout';
import {
  apiNetLift, apiNetLower, apiNetStop, apiDryNow, apiHarvestNow, apiCycleStatus,
} from '../config/api';
import type { CycleStatus } from '../config/api';
import { onValue, getNetCommandRef } from '../config/firebase';

/**
 * Kontrol jaring SeaGrow.
 *
 * Dua tingkatan yang sengaja dipisah:
 *   1. AKSI SIKLUS  — "Jemur" & "Panen". Punya makna dalam siklus budidaya:
 *      tercatat di riwayat, dan penjemuran otomatis turun sendiri oleh ESP32.
 *   2. KENDALI MANUAL — angkat/turun/stop mentah. Untuk uji mekanik & kalibrasi
 *      arah putaran; TIDAK tercatat sebagai penjemuran.
 *
 * Perintah dikirim lewat backend (bukan langsung ke Firebase dari browser) supaya
 * backend bisa mencatatnya ke control_logs — sumber grafik "Aktivitas Panen".
 *
 * Hardware SeaGrow hanya punya stepper jaring — tidak ada pompa air.
 */
export default function Control() {
  const [motorSec, setMotorSec] = useState(25);
  const [busy, setBusy] = useState(false);
  const [status, setStatus] = useState('idle');
  const [action, setAction] = useState('');
  const [cycle, setCycle] = useState<CycleStatus | null>(null);

  const refreshCycle = useCallback(async () => {
    try {
      const res = await apiCycleStatus();
      setCycle(res.data);
      if (res.data.schedule) setMotorSec(res.data.schedule.motorSec);
    } catch {
      setCycle(null);
    }
  }, []);

  useEffect(() => { refreshCycle(); }, [refreshCycle]);

  useEffect(() => {
    const unsub = onValue(getNetCommandRef(), snap => {
      const v = snap.val();
      if (v) { setStatus(v.status || 'idle'); setAction(v.action || ''); }
    });
    return () => unsub();
  }, []);

  const run = async (fn: () => Promise<unknown>, title: string, text: string) => {
    setBusy(true);
    try {
      await fn();
      await refreshCycle();
      Swal.fire({ title, text, icon: 'success', confirmButtonColor: '#0d9488' });
    } catch (e: any) {
      Swal.fire({
        title: 'Perintah Gagal',
        text: e instanceof TypeError
          ? 'Tidak bisa menghubungi server. Pastikan backend berjalan di port 5001.'
          : e?.message || 'Terjadi kesalahan.',
        icon: 'error',
        confirmButtonColor: '#0d9488',
      });
    } finally {
      setBusy(false);
    }
  };

  const confirmThen = async (
    opts: { title: string; html?: string; text?: string; color: string; confirm: string },
    fn: () => Promise<unknown>, okTitle: string, okText: string,
  ) => {
    const r = await Swal.fire({
      title: opts.title,
      html: opts.html,
      text: opts.text,
      icon: 'warning',
      showCancelButton: true,
      confirmButtonText: opts.confirm,
      cancelButtonText: 'Batal',
      confirmButtonColor: opts.color,
    });
    if (r.isConfirmed) run(fn, okTitle, okText);
  };

  const dryingHours = cycle?.schedule?.dryingHours ?? 5;
  const hasCycle = !!cycle?.active;

  const statusColor =
    status === 'executing' ? 'bg-blue-500' :
    status === 'drying'    ? 'bg-purple-500' :
    status === 'pending'   ? 'bg-yellow-500' :
    status === 'done'      ? 'bg-teal-500' :
    status === 'error'     ? 'bg-red-500' : 'bg-gray-400';

  const statusLabel =
    status === 'executing' ? `Motor berjalan — ${action === 'lift' ? 'mengangkat' : 'menurunkan'}` :
    status === 'drying'    ? 'Jaring di atas — sedang dijemur' :
    status === 'pending'   ? 'Menunggu ESP32 mengambil perintah…' :
    status === 'done'      ? 'Selesai' :
    status === 'error'     ? 'Error' : 'Idle';

  return (
    <Layout>
      <header className="mb-6 text-center md:text-left">
        <h2 className="text-4xl font-bold text-gray-800">Kontrol Jaring</h2>
        <p className="text-lg text-gray-600">
          Kendalikan stepper NEMA23 — penjemuran, panen, dan uji mekanik.
        </p>
      </header>

      {/* Status stepper realtime */}
      <div className={`${statusColor} text-white p-4 rounded-lg shadow-lg mb-6
                       flex flex-col md:flex-row md:items-center md:justify-between gap-2`}>
        <div>
          <p className="text-sm opacity-90">Status Stepper</p>
          <h3 className="text-2xl font-bold">{statusLabel}</h3>
        </div>
        <p className="text-sm opacity-90">Diperbarui realtime via Firebase</p>
      </div>

      {/* ── Aksi siklus ── */}
      <div className="bg-white p-6 rounded-lg shadow-lg mb-6">
        <h3 className="text-xl font-bold text-teal-600 mb-1">Aksi Siklus</h3>
        <p className="text-sm text-gray-500 mb-4">
          Tercatat di riwayat siklus. Penjemuran akan turun sendiri — waktunya dihitung
          oleh ESP32, jadi tetap terjadi meski server mati.
        </p>

        {!hasCycle ? (
          <div className="bg-yellow-100 border-l-4 border-yellow-500 text-yellow-800 p-4 rounded">
            <p className="font-bold">Belum ada siklus aktif.</p>
            <p>Isi tanggal tebar benih di halaman <b>Input Jadwal</b> terlebih dahulu.</p>
          </div>
        ) : (
          <>
            <div className="grid gap-4 grid-cols-1 md:grid-cols-2 mb-3">
              <button
                disabled={busy}
                onClick={() => confirmThen(
                  {
                    title: 'Jemur sekarang?',
                    html: `Jaring diangkat dan dijemur <b>${dryingHours} jam</b>, lalu turun sendiri.`,
                    color: '#0d9488', confirm: 'Ya, jemur',
                  },
                  () => apiDryNow(), 'Perintah terkirim',
                  `Jaring diangkat. Turun sendiri setelah ${dryingHours} jam.`,
                )}
                className="py-4 px-6 bg-teal-600 text-white rounded-lg hover:bg-teal-700 transition disabled:opacity-60 font-semibold"
              >
                Jemur Sekarang ({dryingHours} jam)
              </button>

              <button
                disabled={busy}
                onClick={() => confirmThen(
                  {
                    title: 'Panen sekarang?',
                    text: 'Jaring diangkat dan TIDAK diturunkan lagi. Siklus selesai.',
                    color: '#16a34a', confirm: 'Ya, panen',
                  },
                  () => apiHarvestNow(), 'Perintah terkirim',
                  'Jaring diangkat untuk panen. Siklus selesai.',
                )}
                className="py-4 px-6 bg-green-600 text-white rounded-lg hover:bg-green-700 transition disabled:opacity-60 font-semibold"
              >
                Panen Sekarang
              </button>
            </div>

            <p className="text-sm text-gray-600">
              Umur benih <b>hari ke-{cycle!.age}</b>
              {cycle!.canHarvestNow && ' — syarat panen sudah terpenuhi, sistem akan memanen otomatis.'}
              {cycle!.inHarvestWindow && !cycle!.canHarvestNow &&
                ` — sudah masuk jendela panen, tapi ${cycle!.parameters?.reason?.toLowerCase()}.`}
              {cycle!.pastHarvestWindow &&
                ' — sudah lewat hari ke-45, panen otomatis tidak akan terjadi. Gunakan tombol Panen Sekarang.'}
            </p>
          </>
        )}
      </div>

      {/* ── Kendali manual / uji mekanik ── */}
      <div className="bg-white p-6 rounded-lg shadow-lg">
        <h3 className="text-xl font-bold text-gray-700 mb-1">Kendali Manual (Uji Mekanik)</h3>
        <p className="text-sm text-gray-500 mb-4">
          Menggerakkan motor tanpa dicatat sebagai penjemuran. Dipakai untuk mengecek
          arah putaran dan menguji mekanik jaring.
        </p>

        <div className="mb-4 max-w-xs">
          <label htmlFor="motorSec" className="block text-sm font-semibold text-gray-700">
            Durasi Putar Motor (detik)
          </label>
          <input
            id="motorSec" type="number" min={20} max={30} value={motorSec}
            onChange={e => setMotorSec(Number(e.target.value))}
            className="mt-2 w-full p-3 border rounded-lg focus:outline-none focus:ring-2 focus:ring-teal-500"
          />
        </div>

        <div className="grid gap-4 grid-cols-1 md:grid-cols-3">
          <button
            disabled={busy}
            onClick={() => run(() => apiNetLift(motorSec), 'Perintah terkirim',
                               `Jaring diangkat (motor ${motorSec} detik).`)}
            className="py-3 px-6 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition disabled:opacity-60"
          >
            Angkat Jaring
          </button>

          <button
            disabled={busy}
            onClick={() => run(() => apiNetLower(motorSec), 'Perintah terkirim',
                               `Jaring diturunkan (motor ${motorSec} detik).`)}
            className="py-3 px-6 bg-gray-700 text-white rounded-lg hover:bg-gray-800 transition disabled:opacity-60"
          >
            Turunkan Jaring
          </button>

          <button
            disabled={busy}
            onClick={() => confirmThen(
              {
                title: 'Hentikan stepper?',
                text: 'Motor berhenti seketika dan penjemuran yang sedang berjalan dibatalkan.',
                color: '#dc2626', confirm: 'Ya, STOP',
              },
              () => apiNetStop(), 'Perintah terkirim', 'Stepper dihentikan.',
            )}
            className="py-3 px-6 bg-red-600 text-white rounded-lg hover:bg-red-700 transition disabled:opacity-60 font-semibold"
          >
            STOP Darurat
          </button>
        </div>
      </div>
    </Layout>
  );
}
