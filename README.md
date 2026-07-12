# 🌊 SeaGrow — Sistem Monitoring Budidaya Rumput Laut

Dashboard monitoring sensor air real-time dengan kontrol stepper motor jaring.

---

## 🏗️ Arsitektur

```
ESP32 LoRa Gateway (Arduino)
    │
    │  POST /api/sensor/reading  (setiap ada data LoRa masuk)
    ▼
Flask Backend (Python)          ← localhost:5001
    │
    │  push_sensor_to_firebase()
    ▼
Firebase Realtime Database
    ├── sensorData/monitoring real time   ← overwrite (data terbaru)
    └── sensorData/history/<id>           ← append (riwayat)
    │
    │  onValue() listener (WebSocket-like)
    ▼
React Frontend Dashboard        ← localhost:3000
    ├── Tab Sensor  → pH, Salinitas, Suhu, RSSI, Voltase
    ├── Tab Grafik  → LineChart riwayat sensor (Recharts)
    └── Tab Kontrol → Angkat Jaring, Turunkan Jaring, Stop
                        │
                        │  POST /api/control/net/lift|lower|stop
                        ▼
                  Firebase /devices/SEAGROW-T001/command/net
                        │
                        │  ESP32 polling Firebase
                        ▼
                  Stepper Motor NEMA23 + TB6600
```

---

## 📁 Struktur File

```
seagrow/
├── backend/
│   ├── app.py                       ← Flask app utama
│   ├── extensions.py                ← JWT init
│   ├── requirements.txt
│   ├── .env.example                 ← Copy ke .env
│   ├── api/
│   │   ├── auth.py                  ← POST /api/auth/login
│   │   ├── sensor.py                ← GET/POST /api/sensor/*
│   │   └── control.py               ← POST /api/control/net/*
│   └── services/
│       └── firebase_service.py      ← Semua operasi Firebase
│
└── frontend/
    ├── index.html
    ├── package.json
    ├── vite.config.ts
    ├── tsconfig.json
    ├── .env.example                 ← Copy ke .env
    └── src/
        ├── App.tsx                  ← Auth routing
        ├── main.tsx
        ├── config/
        │   ├── firebase.ts          ← Firebase init + refs
        │   └── api.ts               ← Fetch helpers + types
        ├── hooks/
        │   ├── useSensorData.ts     ← Firebase realtime listener
        │   └── useAuth.ts
        └── pages/
            ├── Login.tsx
            └── Dashboard.tsx        ← Main dashboard (3 tab)
```

---

## 🚀 Setup Backend

### 1. Install dependencies

```bash
cd backend
pip install -r requirements.txt
```

### 2. Buat file `.env`

```bash
cp .env.example .env
```

Isi file `.env`:

```env
JWT_SECRET_KEY=ganti-dengan-string-random-aman

# Firebase — download dari Firebase Console
# Project Settings → Service Accounts → Generate new private key
FIREBASE_CRED_PATH=./seagrow-firebase-key.json
FIREBASE_DB_URL=https://seagrow-c2522-default-rtdb.asia-southeast1.firebasedatabase.app
```

### 3. Download Firebase Service Account Key

1. Buka [Firebase Console](https://console.firebase.google.com)
2. Pilih project **seagrow-c2522**
3. ⚙️ Project Settings → **Service accounts**
4. Klik **Generate new private key**
5. Simpan file JSON sebagai `backend/seagrow-firebase-key.json`

### 4. Jalankan backend

```bash
cd backend
python app.py
# → Server berjalan di http://localhost:5001
```

---

## 🚀 Setup Frontend

### 1. Install dependencies

```bash
cd frontend
npm install
```

### 2. Buat file `.env`

```bash
cp .env.example .env
```

Isi `.env` sesuai project Firebase kamu:

```env
VITE_API_BASE_URL=http://localhost:5001
VITE_FIREBASE_API_KEY=AIzaSy...
VITE_FIREBASE_AUTH_DOMAIN=seagrow-c2522.firebaseapp.com
VITE_FIREBASE_DATABASE_URL=https://seagrow-c2522-default-rtdb.asia-southeast1.firebasedatabase.app
VITE_FIREBASE_PROJECT_ID=seagrow-c2522
VITE_FIREBASE_STORAGE_BUCKET=seagrow-c2522.firebasestorage.app
VITE_FIREBASE_MESSAGING_SENDER_ID=85154399098
VITE_FIREBASE_APP_ID=1:85154399098:web:88af1433ea58c7ac634cc3
```

### 3. Jalankan frontend

```bash
npm run dev
# → Buka http://localhost:3000
```

**Login default:** `admin` / `admin123`

---

## ⚙️ Setup Arduino (ESP32 Gateway)

Di file `seagrow_lora_gateway_receiver.ino`, ubah:

```cpp
const char* WIFI_SSID = "NAMA_WIFI_KAMU";
const char* WIFI_PASS = "PASSWORD_WIFI";
const char* BACKEND_SENSOR_URL = "http://IP_LAPTOP:5001/api/sensor/reading";
```

> **Catatan:** IP harus sama jaringan. Cek dengan `ipconfig` (Windows) atau `ifconfig` (Linux/Mac).

---

## 📡 API Endpoints

| Method | Path | Auth | Deskripsi |
|--------|------|------|-----------|
| POST | `/api/auth/login` | — | Login, dapat JWT token |
| POST | `/api/sensor/reading` | — | ESP32 kirim data sensor |
| GET | `/api/sensor/latest` | JWT | Baca sensor terbaru |
| GET | `/api/sensor/history` | JWT | Riwayat sensor |
| POST | `/api/control/net/lift` | JWT | Angkat jaring |
| POST | `/api/control/net/lower` | JWT | Turunkan jaring |
| POST | `/api/control/net/stop` | JWT | Stop stepper |
| GET | `/api/control/net/status` | JWT | Status stepper |

### Contoh request dari ESP32 (sudah sesuai kode Arduino kamu):

```json
POST /api/sensor/reading
{
  "deviceId": "SEAGROW-T001",
  "messageID": 42,
  "pH": 7.85,
  "salinity": 31500,
  "tempC": 27.3,
  "tempF": 81.1,
  "voltagePH": 2.156,
  "voltageSal": 1.834,
  "rssi": -65,
  "errorCount": 0,
  "loraStatus": "online",
  "status": "online"
}
```

---

## 🔥 Firebase Realtime Database Structure

```json
{
  "sensorData": {
    "monitoring real time": {
      "deviceId": "SEAGROW-T001",
      "pH": 7.85,
      "salinity": 31500,
      "tempC": 27.3,
      "tempF": 81.1,
      "rssi": -65,
      "loraStatus": "online",
      "timestamp": "2025-01-15T10:30:00"
    },
    "history": {
      "-abc123": { ... },
      "-abc124": { ... }
    }
  },
  "devices": {
    "SEAGROW-T001": {
      "command": {
        "net": {
          "action": "lift",
          "durationSec": 30,
          "status": "pending",
          "mode": "manual"
        }
      }
    }
  }
}
```

---

## 🌡️ Threshold Kualitas Air (Gracilaria sp.)

| Parameter | Minimum | Maksimum |
|-----------|---------|---------|
| pH | 6.5 | 8.5 |
| Salinitas | 15,000 ppm (15 g/L) | 45,000 ppm (45 g/L) |
| Suhu | 22°C | 32°C |

---

## 🔧 Troubleshooting

**Firebase tidak terhubung:**
- Pastikan `FIREBASE_CRED_PATH` mengarah ke file JSON service account yang valid
- Pastikan `FIREBASE_DB_URL` benar (dari Firebase Console → Realtime Database)
- Aktifkan Realtime Database di Firebase Console

**ESP32 tidak bisa kirim data:**
- Pastikan IP backend benar di kode Arduino
- Pastikan ESP32 dan laptop dalam jaringan WiFi yang sama
- Cek port 5001 tidak diblokir firewall

**Data tidak muncul di dashboard:**
- Cek Firebase Rules di Console: pastikan `read` dan `write` diizinkan
- Cek browser console untuk error Firebase
