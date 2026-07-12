#!/usr/bin/env python3
"""
Simulator transmitter SeaGrow — untuk uji coba tanpa sensor fisik.

Mengirim ke endpoint yang SAMA PERSIS dengan ESP32 asli (POST /api/sensor/reading),
jadi seluruh rantai ikut teruji: MySQL → Firebase → dashboard → keputusan panen.
Backend tidak bisa membedakan ini dari ESP32 sungguhan.

Cara pakai
----------
    # normal: parameter di dalam ambang ideal (memenuhi syarat panen)
    python tools/dummy_sensor.py

    # parameter di LUAR ambang → sistem TIDAK boleh memanen otomatis
    python tools/dummy_sensor.py --bad

    # sekali kirim saja, lalu berhenti
    python tools/dummy_sensor.py --once

    # atur interval & jumlah
    python tools/dummy_sensor.py --interval 5 --count 20

Ambang ideal Gracilaria sp. (sesuai README):
    pH        6.5  – 8.5
    salinitas 15000 – 45000 ppm
    suhu      22   – 32 °C
"""
import argparse
import json
import math
import random
import sys
import time
import urllib.error
import urllib.request

DEFAULT_URL = "http://127.0.0.1:5001/api/sensor/reading"


def buat_pembacaan(i: int, buruk: bool) -> dict:
    """
    Nilai dibuat bergelombang (sinus + derau) supaya grafik di dashboard terlihat
    hidup, bukan garis datar.
    """
    if buruk:
        # Sengaja di luar ambang: suhu terlalu panas, salinitas terlalu pekat,
        # pH terlalu basa. Dipakai untuk membuktikan sistem TIDAK memanen.
        ph   = 9.6 + 0.15 * math.sin(i / 3)
        sal  = 52000 + 900 * math.sin(i / 4)
        temp = 38.5 + 0.6 * math.sin(i / 2.5)
    else:
        ph   = 7.6 + 0.35 * math.sin(i / 3.2) + random.uniform(-0.05, 0.05)
        sal  = 30000 + 4000 * math.sin(i / 4.1) + random.uniform(-400, 400)
        temp = 27.2 + 1.5 * math.sin(i / 2.7) + random.uniform(-0.2, 0.2)

    volt_ph  = 2.05 + random.uniform(-0.05, 0.05)
    volt_sal = 1.80 + random.uniform(-0.05, 0.05)

    return {
        "deviceId":   "SEAGROW-T001",
        "messageID":  i,
        "pH":         round(ph, 2),
        "salinity":   round(sal),
        "tempC":      round(temp, 1),
        "tempF":      round(temp * 9 / 5 + 32, 1),
        "voltagePH":  round(volt_ph, 3),
        "voltageSal": round(volt_sal, 3),
        "errorCount": 0,
        "loraStatus": "online",
        "status":     "online",
    }


def kirim(url: str, data: dict) -> bool:
    req = urllib.request.Request(
        url,
        data=json.dumps(data).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status in (200, 201)
    except urllib.error.URLError as e:
        print(f"  ✗ Gagal menghubungi backend: {e.reason}")
        print(f"    Pastikan `python app.py` sedang berjalan di {url}")
        return False


def main() -> int:
    p = argparse.ArgumentParser(description="Simulator sensor SeaGrow")
    p.add_argument("--url", default=DEFAULT_URL)
    p.add_argument("--interval", type=float, default=10.0, help="jeda antar kiriman (detik)")
    p.add_argument("--count", type=int, default=0, help="jumlah kiriman (0 = tak terbatas)")
    p.add_argument("--once", action="store_true", help="kirim sekali lalu berhenti")
    p.add_argument("--bad", action="store_true",
                   help="kirim parameter di LUAR ambang (uji: sistem tidak boleh memanen)")
    args = p.parse_args()

    total = 1 if args.once else args.count
    mode = "DI LUAR AMBANG (uji gagal panen)" if args.bad else "NORMAL (memenuhi syarat panen)"

    print(f"Simulator transmitter SeaGrow → {args.url}")
    print(f"Mode: {mode}")
    print("Ctrl+C untuk berhenti.\n")

    i = 0
    terkirim = 0
    try:
        while total == 0 or i < total:
            i += 1
            data = buat_pembacaan(i, args.bad)
            ok = kirim(args.url, data)
            if ok:
                terkirim += 1
                print(f"  [{i:3d}] pH {data['pH']:5.2f} | "
                      f"salinitas {data['salinity']:6d} ppm ({data['salinity']/1000:.1f} g/L) | "
                      f"suhu {data['tempC']:5.1f} °C  ✓")
            else:
                return 1

            if total == 0 or i < total:
                time.sleep(args.interval)
    except KeyboardInterrupt:
        print("\nDihentikan.")

    print(f"\nSelesai — {terkirim} pembacaan terkirim.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
