/*****************************************************************
 * SeaGrow — ESP32 NODE STEPPER (Kendali Jaring)
 * ═══════════════════════════════════════════════════════════════
 * Board TERSENDIRI, terpisah dari transmitter sensor.
 * Tugasnya HANYA satu: menggerakkan stepper NEMA23 sesuai perintah dashboard.
 *
 *   WiFi → polling perintah dari Firebase → gerakkan stepper → lapor status
 *
 * TIDAK ada sensor, TIDAK ada LoRa di sini.
 *
 * ── FAIL-SAFE PENJEMURAN (bagian terpenting) ───────────────────────────────
 * Saat backend menyuruh menjemur, ia mengirim `dryingHours` sekaligus.
 * Node ini MENYIMPAN waktu selesai jemur ke NVS (flash) lalu menurunkan jaring
 * SENDIRI ketika waktunya habis — tanpa menunggu perintah kedua dari server.
 *
 * Artinya: kalau backend mati, WiFi putus, ATAU ESP32 ini reboot di tengah
 * penjemuran, jaring TETAP TURUN. Kalau penurunan bergantung pada perintah
 * susulan dari server, jaring bisa tertinggal terjemur berjam-jam dan benih
 * mati kekeringan.
 *
 * ── WIRING STEPPER — COMMON-ANODE (5 V) ───────────────────────────────────
 *
 *   ESP32              TB6600
 *   5V / VIN  ───┬────► PUL+
 *                └────► DIR+
 *   GPIO32  ──────────► PUL-
 *   GPIO33  ──────────► DIR-
 *   ENA+/ENA-        → KOSONG, jangan dipasang
 *   GND ESP32 ────────► GND catu daya TB6600     ← WAJIB
 *
 *   Catu 24-36 V ─────► VCC(+)/GND(-) TB6600
 *   Motor NEMA23 ─────► A+ A- B+ B-
 *
 * Kenapa common-anode: input TB6600 adalah optocoupler yang butuh ~5 V, sedangkan
 * ESP32 hanya keluar 3.3 V. Dengan wiring common-cathode, 3.3 V masih cukup untuk
 * PUL (pulsa cepat berulang) tapi TIDAK cukup untuk DIR (level diam) — motor
 * berputar tapi arah tidak pernah berubah. Sudah terbukti di lapangan.
 *
 * KONSEKUENSI: logika terbalik → pin LOW = sinyal AKTIF. Pulsa dibuat dengan
 * menarik STEP_PIN ke LOW; kondisi diamnya HIGH.
 *
 * ── Library (Library Manager) ─────────────────────────────────────────────
 *   - ArduinoJson
 *****************************************************************/

#include <WiFi.h>
#include <HTTPClient.h>
#include <WiFiClientSecure.h>
#include <Preferences.h>
#include <ArduinoJson.h>
#include <time.h>

// Perbesar stack loop() dari 8 KB (default) menjadi 16 KB.
//
// WAJIB. Firebase diakses lewat HTTPS, dan handshake TLS (mbedTLS) sendirian butuh
// sekitar 10 KB stack. Dengan jatah default, board ini CRASH & REBOOT tiap kali
// mencoba menghubungi Firebase — mati sebelum sempat mencetak apa pun, sehingga
// perintah jaring selamanya berstatus "pending" dan motor tidak pernah bergerak.
//
// Transmitter tidak butuh ini karena dia bicara HTTP biasa ke backend lokal (tanpa TLS).
SET_LOOP_TASK_STACK_SIZE(16 * 1024);

// ══════════════════════════════════════════════════════════════════
//  KONFIGURASI — UBAH BAGIAN INI
// ══════════════════════════════════════════════════════════════════
const char* WIFI_SSID = "iPhone";
const char* WIFI_PASS = "kuda1234";

const char* DEVICE_ID = "SEAGROW-T001";   // harus sama dengan yang dipakai backend

// Firebase Realtime Database (region asia-southeast1)
const char* FIREBASE_HOST =
  "seagrow-c2522-default-rtdb.asia-southeast1.firebasedatabase.app";

// ══════════════════════════════════════════════════════════════════
//  PIN & STEPPER
// ══════════════════════════════════════════════════════════════════
#define STEP_PIN     32     // ke PUL- (TB6600)
#define DIR_PIN      33     // ke DIR- (TB6600)
// ENA tidak dipakai: kabelnya dikosongkan, driver selalu aktif. Motor dihentikan
// cukup dengan berhenti mengirim pulsa. Ini membuang satu variabel (polaritas ENA)
// yang paling mudah tertukar. Motor jadi selalu berenergi & terasa hangat — normal.

#define MICROSTEPPING   16     // WAJIB sama dengan DIP switch TB6600
#define STEPS_PER_REV  200
#define STEPPER_RPM    100

// Pulsa STEP dihasilkan PERANGKAT KERAS (LEDC), bukan oleh loop perangkat lunak.
//
// Versi sebelumnya memakai task FreeRTOS yang menghasilkan pulsa dengan
// delayMicroseconds(). delayMicroseconds() itu busy-wait — task-nya TIDAK PERNAH
// melepas CPU. Karena prioritasnya (2) lebih tinggi daripada loop() (1) dan keduanya
// di core 1, begitu motor berputar loop() berhenti total dijalankan. Akibatnya:
// motor tidak pernah berhenti sendiri, STOP darurat mati suri, dan watchdog mereset
// board — persis saat motor mulai bergerak.
//
// LEDC mengeluarkan gelombang kotak sendiri di latar belakang. CPU bebas sepenuhnya,
// timing pulsanya justru lebih rapi, dan loop() tetap responsif selama motor berjalan.
#define STEP_FREQ_HZ   ((uint32_t)((STEPPER_RPM / 60.0) * STEPS_PER_REV * MICROSTEPPING))
#define STEP_RES_BITS  8
#define DUTY_PULSA     128    // 50% → deretan pulsa
#define DUTY_DIAM      255    // penuh → pin tetap HIGH; common-anode: opto mati = diam

// Arah putaran. Kalau saat diuji terbalik (disuruh naik malah turun),
// cukup tukar HIGH <-> LOW di dua baris ini.
#define DIR_LIFT   HIGH
#define DIR_LOWER  LOW

const uint32_t COMMAND_POLL_MS = 10000;   // cek perintah tiap 10 detik

// ══════════════════════════════════════════════════════════════════
//  STATE
// ══════════════════════════════════════════════════════════════════
Preferences prefs;

enum NetState {
  NET_IDLE,       // diam
  NET_LIFTING,    // motor berputar mengangkat
  NET_DRYING,     // jaring di atas, sedang dijemur
  NET_LOWERING    // motor berputar menurunkan
};
volatile NetState netState     = NET_IDLE;
volatile bool     motorRunning = false;

uint32_t motorStopAtMs  = 0;   // kapan motor berhenti berputar (millis)
time_t   dryingEndEpoch = 0;   // kapan jemur selesai (epoch NTP; 0 = tidak menjemur)

// WAJIB 64-bit. Backend mengirim commandId berupa epoch MILIDETIK (13 digit, mis.
// 1783826934647), sedangkan `long` di ESP32 hanya 32-bit — batasnya 2.147.483.647.
// Angkanya tidak muat, ArduinoJson menyerah dan mengembalikan 0, lalu perintahnya
// dibuang oleh penjaga `if (cmdId == 0)`. Akibatnya SETIAP perintah diabaikan diam-diam
// dan status tidak pernah lepas dari "pending" meski board sehat dan rajin polling.
int64_t  lastCommandId  = 0;   // deduplikasi perintah

const char* NVS_NS       = "seagrow";
const char* NVS_DRY_END  = "dryEnd";
const char* NVS_LAST_CMD = "lastCmd";

// ══════════════════════════════════════════════════════════════════
//  STEPPER
// ══════════════════════════════════════════════════════════════════
void startMotor(int dir, int seconds) {
  digitalWrite(DIR_PIN, dir);
  delay(50);                      // jeda agar level DIR stabil sebelum stepping
  motorStopAtMs = millis() + (uint32_t)seconds * 1000UL;
  motorRunning  = true;
  ledcWrite(STEP_PIN, DUTY_PULSA);
  Serial.printf("[Stepper] Mulai %s selama %d detik (%u Hz)\n",
                dir == DIR_LIFT ? "ANGKAT" : "TURUN", seconds, (unsigned)STEP_FREQ_HZ);
}

void stopMotor() {
  motorRunning = false;
  ledcWrite(STEP_PIN, DUTY_DIAM);   // pin diam di HIGH → optocoupler mati
  Serial.println("[Stepper] Motor berhenti");
}

// ══════════════════════════════════════════════════════════════════
//  FIREBASE (REST)
// ══════════════════════════════════════════════════════════════════
// Satu klien TLS dipakai bersama, dibuat sekali di .bss — bukan di stack tiap panggilan.
// WiFiClientSecure itu objek besar; membuatnya ulang tiap 10 detik memakan stack yang
// justru sedang dibutuhkan handshake TLS, dan memancing fragmentasi heap jangka panjang.
WiFiClientSecure fbClient;

String firebaseUrl(const String& path) {
  return "https://" + String(FIREBASE_HOST) + path + ".json";
}

/** Laporkan status perintah kembali ke Firebase supaya dashboard tahu. */
void reportStatus(const char* status, const String& detail = "") {
  if (WiFi.status() != WL_CONNECTED) return;

  HTTPClient http;

  String url = firebaseUrl("/devices/" + String(DEVICE_ID) + "/command/net");
  if (!http.begin(fbClient, url)) return;
  http.addHeader("Content-Type", "application/json");

  StaticJsonDocument<128> doc;
  doc["status"] = status;
  if (detail.length()) doc["detail"] = detail;
  String body;
  serializeJson(doc, body);

  http.PATCH(body);               // PATCH = update sebagian, perintahnya tidak tertimpa
  http.end();
}

/**
 * Detak jantung. Ditulis tiap kali polling, sebelum perintah dibaca.
 *
 * Gunanya untuk membedakan dua kegagalan yang dari luar terlihat sama persis
 * (perintah tetap "pending"): board ini MATI/tidak terhubung, atau board ini hidup
 * tapi perintahnya tidak jalan. Tanpa ini, satu-satunya cara tahu adalah menancapkan
 * kabel USB dan membaca Serial Monitor.
 *
 * Kalau devices/<id>/stepper/lastSeen di Firebase tidak pernah berubah → board mati
 * atau tidak dapat WiFi. Kalau berubah tiap 10 detik → board hidup, cari masalah lain.
 */
void reportHeartbeat() {
  if (WiFi.status() != WL_CONNECTED) return;

  HTTPClient http;

  String url = firebaseUrl("/devices/" + String(DEVICE_ID) + "/stepper");
  if (!http.begin(fbClient, url)) return;
  http.addHeader("Content-Type", "application/json");

  const char* stateName[] = {"idle", "lifting", "drying", "lowering"};

  StaticJsonDocument<192> doc;
  doc["online"]   = true;
  doc["ip"]       = WiFi.localIP().toString();
  doc["rssi"]     = WiFi.RSSI();
  doc["state"]    = stateName[netState];
  doc["lastSeen"] = (long)time(nullptr);
  doc["uptimeS"]  = (long)(millis() / 1000);

  String body;
  serializeJson(doc, body);
  http.PUT(body);
  http.end();
}

/** Ambil perintah jaring terbaru dari Firebase. */
void pollCommand() {
  // Setiap kegagalan di bawah ini DILAPORKAN ke Serial. Sebelumnya semuanya diam-diam
  // `return`, jadi board yang gagal menghubungi Firebase terlihat sama persis dengan
  // board yang sehat tapi tidak ada perintah — mustahil dibedakan saat mencari masalah.
  if (WiFi.status() != WL_CONNECTED) {
    Serial.println("[Poll] WiFi putus — perintah tidak bisa diambil");
    return;
  }

  HTTPClient http;

  String url = firebaseUrl("/devices/" + String(DEVICE_ID) + "/command/net");
  if (!http.begin(fbClient, url)) {
    Serial.println("[Poll] Gagal membuka koneksi ke Firebase");
    return;
  }

  int code = http.GET();
  if (code != 200) {
    Serial.printf("[Poll] Firebase menolak, HTTP %d\n", code);
    http.end();
    return;
  }

  String payload = http.getString();
  http.end();
  if (payload == "null" || payload.length() < 5) {
    Serial.println("[Poll] Belum ada perintah");
    return;
  }

  StaticJsonDocument<512> doc;
  if (deserializeJson(doc, payload)) {
    Serial.println("[Firebase] Perintah tidak terbaca (JSON rusak)");
    return;
  }

  int64_t     cmdId  = doc["commandId"].as<int64_t>();
  const char* action = doc["action"]      | "";
  int  motorSec      = doc["motorSec"]    | 25;
  int  dryingHours   = doc["dryingHours"] | 0;

  // STOP darurat dilayani lebih dulu — bahkan saat motor sedang berjalan.
  if (strcmp(action, "stop") == 0 && cmdId != lastCommandId) {
    lastCommandId = cmdId;
    prefs.putLong64(NVS_LAST_CMD, cmdId);
    stopMotor();
    netState = NET_IDLE;
    dryingEndEpoch = 0;
    prefs.putLong64(NVS_DRY_END, 0);
    Serial.println("[Perintah] STOP DARURAT");
    reportStatus("done", "stop");
    return;
  }

  if (cmdId == 0 || cmdId == lastCommandId) return;   // perintah lama → abaikan
  if (netState != NET_IDLE) {
    Serial.println("[Poll] Ada perintah baru tapi motor sedang sibuk — ditunda");
    return;
  }

  lastCommandId = cmdId;
  prefs.putLong64(NVS_LAST_CMD, cmdId);

  if (strcmp(action, "lift") == 0) {
    Serial.printf("[Perintah] ANGKAT — motor %ds, jemur %d jam\n", motorSec, dryingHours);
    reportStatus("executing");
    startMotor(DIR_LIFT, motorSec);
    netState = NET_LIFTING;

    if (dryingHours > 0) {
      // Simpan waktu SELESAI (epoch), bukan sisa durasi. Kalau yang disimpan sisa
      // durasi lalu ESP32 reboot, hitungannya mulai dari nol lagi dan jaring
      // terjemur jauh lebih lama dari seharusnya.
      dryingEndEpoch = time(nullptr) + (time_t)dryingHours * 3600;
      prefs.putLong64(NVS_DRY_END, (int64_t)dryingEndEpoch);
    } else {
      dryingEndEpoch = 0;         // panen: jaring tidak diturunkan lagi
      prefs.putLong64(NVS_DRY_END, 0);
    }
  }
  else if (strcmp(action, "lower") == 0) {
    Serial.printf("[Perintah] TURUN — motor %ds\n", motorSec);
    reportStatus("executing");
    startMotor(DIR_LOWER, motorSec);
    netState = NET_LOWERING;
    dryingEndEpoch = 0;
    prefs.putLong64(NVS_DRY_END, 0);
  }
}

/** State machine jaring — dipanggil tiap loop(). */
void updateNetState() {
  // Motor selesai berputar?
  if (motorRunning && (int32_t)(millis() - motorStopAtMs) >= 0) {
    stopMotor();

    if (netState == NET_LIFTING) {
      if (dryingEndEpoch > 0) {
        netState = NET_DRYING;
        Serial.println("[Jaring] Di atas — mulai menjemur");
        reportStatus("drying");
      } else {
        netState = NET_IDLE;
        Serial.println("[Jaring] Terangkat (panen). Siklus selesai.");
        reportStatus("done", "harvest");
      }
    }
    else if (netState == NET_LOWERING) {
      netState = NET_IDLE;
      Serial.println("[Jaring] Sudah turun kembali");
      reportStatus("done");
    }
  }

  // Waktu jemur habis → TURUNKAN SENDIRI.
  // Inilah fail-safe-nya: tidak menunggu perintah apa pun dari server.
  if (netState == NET_DRYING && dryingEndEpoch > 0) {
    if (time(nullptr) >= dryingEndEpoch) {
      Serial.println("[Jaring] Waktu jemur habis — menurunkan jaring sendiri");
      dryingEndEpoch = 0;
      prefs.putLong64(NVS_DRY_END, 0);
      startMotor(DIR_LOWER, 25);
      netState = NET_LOWERING;
    }
  }
}

/**
 * Dipanggil sekali saat boot: kalau ESP32 mati/reboot di tengah penjemuran,
 * lanjutkan hitungannya — atau kalau waktunya sudah lewat, langsung turunkan.
 */
void restoreDryingState() {
  lastCommandId = prefs.getLong64(NVS_LAST_CMD, 0);
  int64_t saved = prefs.getLong64(NVS_DRY_END, 0);
  if (saved <= 0) return;

  time_t now = time(nullptr);
  if (now < 1700000000) {         // jam NTP belum sinkron → belum bisa dipercaya
    Serial.println("[Boot] Waktu belum sinkron — penjemuran dilanjutkan, dicek nanti");
    dryingEndEpoch = (time_t)saved;
    netState = NET_DRYING;
    return;
  }

  if (now >= (time_t)saved) {
    Serial.println("[Boot] Reboot saat menjemur & waktunya SUDAH lewat — turunkan sekarang");
    dryingEndEpoch = 0;
    prefs.putLong64(NVS_DRY_END, 0);
    startMotor(DIR_LOWER, 25);
    netState = NET_LOWERING;
  } else {
    Serial.printf("[Boot] Reboot saat menjemur — lanjut, sisa %ld menit\n",
                  (long)(((time_t)saved - now) / 60));
    dryingEndEpoch = (time_t)saved;
    netState = NET_DRYING;
  }
}

// ══════════════════════════════════════════════════════════════════
//  SETUP
// ══════════════════════════════════════════════════════════════════
void setup() {
  Serial.begin(115200);
  delay(200);
  Serial.println("\n=== SeaGrow — Node Stepper (Kendali Jaring) ===");

  // Kalau board pernah crash, alasannya tercetak di sini. Reboot berulang tanpa
  // keterangan adalah gejala yang paling membingungkan untuk dilacak.
  Serial.printf("Sebab boot: %d (1=power-on, 4=panic/WDT, 6=brownout)  |  RAM bebas: %u B\n",
                (int)esp_reset_reason(), (unsigned)ESP.getFreeHeap());

  fbClient.setInsecure();   // tanpa validasi sertifikat — cukup untuk keperluan ini

  pinMode(DIR_PIN, OUTPUT);
  digitalWrite(DIR_PIN, DIR_LIFT);

  // LEDC mengambil alih STEP_PIN — pinMode tidak diperlukan lagi.
  if (!ledcAttach(STEP_PIN, STEP_FREQ_HZ, STEP_RES_BITS)) {
    Serial.println("✗ LEDC gagal disiapkan — motor tidak akan berputar!");
  }
  ledcWrite(STEP_PIN, DUTY_DIAM);  // mulai dalam kondisi diam (pin HIGH)
  motorRunning = false;

  // ── WiFi ──
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASS);
  Serial.print("WiFi");
  for (int i = 0; i < 40 && WiFi.status() != WL_CONNECTED; i++) {
    delay(500);
    Serial.print(".");
  }
  if (WiFi.status() == WL_CONNECTED) {
    Serial.println(" OK  " + WiFi.localIP().toString());
  } else {
    Serial.println(" GAGAL — perintah jaring tidak akan diterima!");
  }

  // ── NTP: wajib, dipakai menghitung kapan penjemuran selesai ──
  configTime(7 * 3600, 0, "pool.ntp.org", "time.google.com");   // WIB (UTC+7)
  for (int i = 0; i < 20 && time(nullptr) < 1700000000; i++) delay(500);
  Serial.printf("Waktu NTP: %ld\n", (long)time(nullptr));

  prefs.begin(NVS_NS, false);
  restoreDryingState();           // lanjutkan penjemuran kalau tadi sempat reboot

  Serial.println("=== Siap menunggu perintah dari dashboard ===\n");
}

// ══════════════════════════════════════════════════════════════════
//  LOOP
// ══════════════════════════════════════════════════════════════════
void loop() {
  static uint32_t tCmd = 0;
  uint32_t now = millis();

  if (now - tCmd >= COMMAND_POLL_MS) {
    tCmd = now;
    reportHeartbeat();
    pollCommand();
  }

  updateNetState();               // dicek tiap loop, bukan tiap interval
  delay(10);
}
