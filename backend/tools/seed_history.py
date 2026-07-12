#!/usr/bin/env python3
"""
Pengisi riwayat sensor — untuk menguji tampilan grafik tanpa menunggu berjam-jam.

Bedanya dengan dummy_sensor.py:
    dummy_sensor.py   meniru ESP32: POST ke /api/sensor/reading, cap waktu = SEKARANG.
                      Dipakai untuk menguji rantai lengkap (MySQL → Firebase → dashboard).
    seed_history.py   menulis langsung ke MySQL dengan cap waktu MUNDUR, tersebar rata.
                      Dipakai supaya grafik punya bentuk gelombang, bukan 60 titik
                      yang menumpuk di satu detik yang sama.

PERINGATAN: data ini PALSU. Jangan sampai terbawa ke bab hasil skripsi.
Hapus semuanya sebelum mengambil data penelitian sungguhan:

    python tools/seed_history.py --hapus

Cara pakai
----------
    python tools/seed_history.py                  # 6 jam terakhir, tiap 5 menit
    python tools/seed_history.py --jam 24         # 24 jam terakhir
    python tools/seed_history.py --jam 3 --menit 2
    python tools/seed_history.py --hapus          # buang semua data sensor
"""
import argparse
import math
import os
import random
import sys
from datetime import datetime, timedelta

# Skrip ini ada di backend/tools/, sedangkan app.py ada di backend/. Tanpa baris ini,
# `python tools/seed_history.py` gagal menemukan modulnya.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app
from extensions import db
from models import SensorReading
from services import firebase_service as fb

# Grafik dashboard membaca dari FIREBASE, bukan dari MySQL. Jadi menulis ke MySQL saja
# tidak cukup — datanya ada, tapi grafiknya tetap kosong. Keduanya harus diisi.
DEVICE_ID = "SEAGROW-DUMMY"   # sengaja dibedakan dari SEAGROW-T001 (ESP32 asli),
                              # supaya data palsu selalu bisa dipisahkan dari data nyata.


def bentuk_gelombang(i: int) -> dict:
    """
    Tiga gelombang dengan periode berbeda supaya grafiknya tidak terlihat seragam,
    ditambah derau kecil. Semuanya tetap di dalam ambang ideal Gracilaria sp.
    """
    ph   = 7.6  + 0.45 * math.sin(i / 9.0)  + random.uniform(-0.04, 0.04)
    sal  = 30000 + 5000 * math.sin(i / 13.0) + random.uniform(-350, 350)
    temp = 27.5 + 2.2  * math.sin(i / 7.0)  + random.uniform(-0.15, 0.15)
    return {"ph": round(ph, 2), "sal": round(sal), "temp": round(temp, 1)}


def main() -> int:
    p = argparse.ArgumentParser(description="Isi riwayat sensor dengan data gelombang")
    p.add_argument("--jam",   type=int, default=6,  help="rentang mundur ke belakang (jam)")
    p.add_argument("--menit", type=int, default=5,  help="jarak antar titik (menit)")
    p.add_argument("--hapus", action="store_true",  help="hapus SEMUA data sensor lalu keluar")
    args = p.parse_args()

    app = create_app()
    with app.app_context():
        fb.init_firebase()

        if args.hapus:
            n = SensorReading.query.delete()
            db.session.commit()
            print(f"MySQL   : {n} baris data sensor dihapus.")

            # Firebase harus ikut dibersihkan. Kalau hanya MySQL yang dikosongkan,
            # grafik dashboard TETAP menampilkan data lama — karena grafik membacanya
            # dari Firebase, bukan dari MySQL.
            ref_h = fb._ref(fb.HISTORY_PATH)
            ref_r = fb._ref(fb.REALTIME_PATH)
            if ref_h is None:
                print("Firebase: tidak aktif — riwayat di Firebase TIDAK terhapus.")
            else:
                ref_h.delete()
                ref_r.delete()
                print("Firebase: riwayat & data terbaru dihapus.")
            return 0

        jumlah = (args.jam * 60) // args.menit
        if jumlah < 2:
            print("Rentang terlalu pendek — perbesar --jam atau perkecil --menit.")
            return 1

        ref_hist = fb._ref(fb.HISTORY_PATH)
        ref_rt   = fb._ref(fb.REALTIME_PATH)
        if ref_hist is None:
            print("⚠️  Firebase tidak aktif — data hanya masuk MySQL, GRAFIK AKAN TETAP KOSONG.")

        sekarang = datetime.utcnow()
        terakhir = None

        for i in range(jumlah):
            # Titik tertua dibuat lebih dulu supaya urutan id (dan push-key Firebase,
            # yang urut berdasarkan waktu pembuatan) ikut naik searah waktu.
            waktu = sekarang - timedelta(minutes=args.menit * (jumlah - 1 - i))
            g = bentuk_gelombang(i)

            db.session.add(SensorReading(
                device_id=DEVICE_ID,
                message_id=i + 1,
                ph=g["ph"],
                salinity=g["sal"],
                temp_c=g["temp"],
                temp_f=round(g["temp"] * 9 / 5 + 32, 1),
                voltage_ph=round(2.05 + random.uniform(-0.04, 0.04), 3),
                voltage_sal=round(1.80 + random.uniform(-0.04, 0.04), 3),
                error_count=0,
                lora_status="online",
                status="online",
                timestamp=waktu,
            ))

            terakhir = {
                "deviceId":   DEVICE_ID,
                "messageId":  i + 1,
                "pH":         g["ph"],
                "salinity":   g["sal"],
                "tempC":      g["temp"],
                "tempF":      round(g["temp"] * 9 / 5 + 32, 1),
                "voltagePH":  2.05,
                "voltageSal": 1.80,
                "rssi":       None,
                "errorCount": 0,
                "loraStatus": "online",
                "status":     "online",
                "timestamp":  waktu.isoformat(),
            }
            if ref_hist is not None:
                ref_hist.push(terakhir)

        db.session.commit()

        # Kartu ringkasan di dashboard membaca node "monitoring real time", bukan history.
        if ref_rt is not None and terakhir is not None:
            ref_rt.set(terakhir)

        print(f"{jumlah} pembacaan dibuat — {args.jam} jam terakhir, tiap {args.menit} menit.")
        print("MySQL   : terisi.")
        print(f"Firebase: {'terisi (grafik akan bergelombang)' if ref_hist is not None else 'TIDAK terisi'}.")
        print(f"Semuanya bertanda deviceId '{DEVICE_ID}' agar mudah dipisahkan dari data asli.")
        print("Hapus dengan: python tools/seed_history.py --hapus")
    return 0


if __name__ == "__main__":
    sys.exit(main())
