/*****************************************************************
 * SeaGrow — ESP32 TRANSMITTER (Node Sensor Tambak)
 * ═══════════════════════════════════════════════════════════════
 * Board ini HANYA mengurus sensor. Tugasnya:
 *   1. Baca sensor     : pH & salinitas (ADS1115), suhu (DS18B20)
 *   2. Kirim LoRa      : ke receiver untuk ditampilkan di LCD
 *   3. POST ke backend : /api/sensor/reading → MySQL + Firebase → dashboard
 *
 * TIDAK ADA KODE STEPPER DI SINI.
 * Stepper NEMA23 dikendalikan board TERPISAH: Final_Code_Stepper.
 * Jangan sambungkan TB6600 ke board ini.
 *
 * ── Library yang perlu di-install lewat Library Manager ────────────────────
 *   - LoRa (Sandeep Mistry)
 *   - Adafruit ADS1X15
 *   - OneWire + DallasTemperature
 *   - ArduinoJson
 *
 * Blynk sudah DICABUT. Kendali jaring murni dari dashboard SeaGrow.
 *****************************************************************/

#include <WiFi.h>
#include <HTTPClient.h>
#include <ArduinoJson.h>

#include <Wire.h>
#include <SPI.h>
#include <LoRa.h>
#include <Adafruit_ADS1X15.h>
#include <OneWire.h>
#include <DallasTemperature.h>
#include <math.h>

// ══════════════════════════════════════════════════════════════════
//  KONFIGURASI — UBAH BAGIAN INI
// ══════════════════════════════════════════════════════════════════
// PENTING: ESP32 harus ikut WiFi yang SAMA dengan laptop yang menjalankan backend.
// Kalau beda jaringan, ESP32 tidak akan bisa menjangkau backend meski IP-nya benar.
const char* WIFI_SSID = "iPhone";
const char* WIFI_PASS = "kuda1234";

// IP laptop tempat backend Flask berjalan — lihat baris "Running on http://…:5001"
// saat `python app.py` dijalankan (BUKAN 127.0.0.1, itu hanya untuk laptop sendiri).
//
// CATATAN: IP ini diberikan DHCP dan bisa BERUBAH tiap ganti jaringan atau reboot
// router. Kalau ESP32 tiba-tiba gagal kirim data, cek dulu IP-nya masih sama.
const char* BACKEND_HOST = "172.20.10.4";
const int   BACKEND_PORT = 5001;

const char* DEVICE_ID = "SEAGROW-T001";

// ══════════════════════════════════════════════════════════════════
//  PIN
// ══════════════════════════════════════════════════════════════════
#define LORA_SS       5
#define LORA_RST     14
#define LORA_DIO0     2

#define RELAY1_PIN   26
#define RELAY2_PIN   27

#define ONE_WIRE_BUS 15

// ══════════════════════════════════════════════════════════════════
//  LORA — HARUS SAMA PERSIS DENGAN RECEIVER
//
//  Sebelumnya transmitter memakai default LoRa.begin() (SF7, CRC mati),
//  sedangkan receiver disetel SF12 + CRC nyala. Radio dengan spreading factor
//  berbeda TIDAK AKAN PERNAH saling mendengar — itu salah satu sebab LCD
//  receiver tidak pernah menampilkan data.
// ══════════════════════════════════════════════════════════════════
#define LORA_FREQ      433E6
#define LORA_SF           12
#define LORA_BW        125E3
#define LORA_CR            5
#define LORA_PREAMBLE      8
#define LORA_SYNCWORD   0x12

// ══════════════════════════════════════════════════════════════════
//  INTERVAL
// ══════════════════════════════════════════════════════════════════
const uint32_t SENSOR_INTERVAL_MS  = 1000;
const uint32_t LORA_INTERVAL_MS    = 5000;
const uint32_t BACKEND_INTERVAL_MS = 15000;   // POST tiap 15 detik

// ══════════════════════════════════════════════════════════════════
//  OBJEK & STATE
// ══════════════════════════════════════════════════════════════════
Adafruit_ADS1115 ads;
OneWire oneWire(ONE_WIRE_BUS);
DallasTemperature suhuSensor(&oneWire);

float nilai_pH        = 0;
float nilai_salinitas = 0;
float suhuC           = 0;
float voltPH          = 0;
float voltSal         = 0;
int   errorCount      = 0;
uint32_t messageID    = 0;

bool  adsOk           = false;   // ADS1115 terdeteksi?
bool  loraOk          = false;   // radio LoRa terdeteksi?
bool  suhuOk          = false;   // DS18B20 terbaca?

// ══════════════════════════════════════════════════════════════════
//  SENSOR
// ══════════════════════════════════════════════════════════════════
void bacaSensor() {
  if (adsOk) {
    int16_t adc_pH = ads.readADC_SingleEnded(1);
    voltPH   = adc_pH * 4.096 / 32767.0;
    nilai_pH = -0.4010 * voltPH + 4.0214;

    int16_t adc_sal = ads.readADC_SingleEnded(0);
    voltSal         = adc_sal * 4.096 / 32767.0;
    nilai_salinitas = exp((voltSal + 0.310) / 0.4112);
  }

  suhuSensor.requestTemperatures();
  float t = suhuSensor.getTempCByIndex(0);
  if (t == DEVICE_DISCONNECTED_C || t == -127.0) {
    errorCount++;
    suhuOk = false;
    Serial.println("[Suhu] ERROR membaca DS18B20");
  } else {
    suhuC   = t;
    suhuOk  = true;
  }
}

/**
 * Format LoRa dibuat SAMA PERSIS dengan yang diurai receiver:
 *   ID:123|pH:7.50|Sal:35000|TempC:25.50|TempF:77.90|V1:2.345|V2:1.234|T:12345|E:0
 *
 * Sebelumnya transmitter mengirim "pH: 7.50 | Salinitas: ... | Suhu: ..." sementara
 * receiver mencari "ID:" dan "|Sal:". Karena tidak ketemu, parser langsung menyerah
 * dan LCD tidak pernah ter-update.
 */
void kirimLoRa() {
  if (!loraOk) return;
  messageID++;

  // Sensor yang mati dikirim sebagai "ERR", bukan sebagai 0. Receiver sudah tahu cara
  // membacanya dan akan menampilkan "ERROR" di LCD alih-alih angka yang menyesatkan —
  // kemampuan itu sudah ada di sana sejak awal, tinggal dipakai.
  String sPH   = adsOk  ? String(nilai_pH, 2)        : "ERR";
  String sSal  = adsOk  ? String(nilai_salinitas, 0) : "ERR";
  String sV1   = adsOk  ? String(voltPH, 3)          : "ERR";
  String sV2   = adsOk  ? String(voltSal, 3)         : "ERR";
  String sTC   = suhuOk ? String(suhuC, 2)                       : "ERR";
  String sTF   = suhuOk ? String(suhuC * 9.0 / 5.0 + 32.0, 2)    : "ERR";

  String msg = "ID:" + String(messageID) +
               "|pH:"    + sPH +
               "|Sal:"   + sSal +
               "|TempC:" + sTC +
               "|TempF:" + sTF +
               "|V1:"    + sV1 +
               "|V2:"    + sV2 +
               "|T:"     + String(millis() / 1000) +
               "|E:"     + String(errorCount);

  LoRa.beginPacket();
  LoRa.print(msg);
  LoRa.endPacket();
  Serial.println("LoRa >> " + msg);
}

/** POST data sensor ke backend → MySQL + Firebase → dashboard. */
void kirimKeBackend() {
  if (WiFi.status() != WL_CONNECTED) return;

  WiFiClient client;
  HTTPClient http;
  String url = "http://" + String(BACKEND_HOST) + ":" + String(BACKEND_PORT) +
               "/api/sensor/reading";
  if (!http.begin(client, url)) return;
  http.addHeader("Content-Type", "application/json");
  http.setTimeout(5000);

  // Field sensor yang MATI sengaja TIDAK DIKIRIM sama sekali — bukan dikirim sebagai 0.
  //
  // pH 0 dan salinitas 0 adalah nilai yang sah secara fisik (asam pekat, air tawar
  // murni), jadi backend tidak punya cara membedakan "diukur dan hasilnya nol" dari
  // "sensornya memang tidak ada". Dengan tidak mengirim field-nya, kolomnya jadi NULL
  // di database: jujur, tidak merusak grafik, dan tidak pernah lolos uji ambang panen.
  StaticJsonDocument<384> doc;
  doc["deviceId"]   = DEVICE_ID;
  doc["messageID"]  = messageID;
  if (adsOk) {
    doc["pH"]         = nilai_pH;
    doc["salinity"]   = nilai_salinitas;
    doc["voltagePH"]  = voltPH;
    doc["voltageSal"] = voltSal;
  }
  if (suhuOk) {
    doc["tempC"]      = suhuC;
    doc["tempF"]      = suhuC * 9.0 / 5.0 + 32.0;
  }
  doc["errorCount"] = errorCount;
  doc["loraStatus"] = "online";
  doc["status"]     = (adsOk && suhuOk) ? "online" : "degraded";
  // rssi tidak dikirim: RSSI hanya diketahui receiver, dan receiver tidak punya WiFi.

  // Tidak ada satu pun sensor hidup → tidak ada yang perlu dilaporkan.
  if (!adsOk && !suhuOk) { http.end(); return; }

  String body;
  serializeJson(doc, body);

  int code = http.POST(body);
  if (code == 200 || code == 201) Serial.println("[Backend] Data sensor terkirim");
  else Serial.printf("[Backend] Gagal kirim, HTTP %d\n", code);
  http.end();
}

// ══════════════════════════════════════════════════════════════════
//  RELAY (perilaku lama dipertahankan)
// ══════════════════════════════════════════════════════════════════
void taskRelay(void* param) {
  for (;;) {
    digitalWrite(RELAY1_PIN, LOW);
    digitalWrite(RELAY2_PIN, HIGH);
    vTaskDelay(120000 / portTICK_PERIOD_MS);
    digitalWrite(RELAY1_PIN, HIGH);
    digitalWrite(RELAY2_PIN, LOW);
    vTaskDelay(120000 / portTICK_PERIOD_MS);
  }
}

// ══════════════════════════════════════════════════════════════════
//  SETUP
// ══════════════════════════════════════════════════════════════════
void setup() {
  Serial.begin(115200);
  delay(200);
  Serial.println("\n=== SeaGrow — Transmitter (Node Sensor) ===");

  pinMode(RELAY1_PIN, OUTPUT);
  pinMode(RELAY2_PIN, OUTPUT);
  digitalWrite(RELAY1_PIN, HIGH);
  digitalWrite(RELAY2_PIN, HIGH);

  suhuSensor.begin();

  // Perangkat yang tidak terdeteksi TIDAK lagi menghentikan board.
  //
  // Sebelumnya `while (1) delay(1000)` di sini membuat board mati total sebelum WiFi
  // sempat dinyalakan — jadi kalau ADS1115 belum ditancapkan, transmitter tidak pernah
  // konek WiFi, tidak pernah kirim apa pun, dan Serial Monitor cuma menampilkan satu
  // baris error. Sekarang bagian yang masih hidup tetap jalan, dan yang mati dilaporkan.
  adsOk = ads.begin();
  if (adsOk) {
    ads.setGain(GAIN_ONE);
    Serial.println("✓ ADS1115 siap");
  } else {
    Serial.println("✗ ADS1115 tidak terdeteksi — pH & salinitas tidak akan terbaca");
  }

  // ── LoRa (parameter identik dengan receiver) ──
  LoRa.setPins(LORA_SS, LORA_RST, LORA_DIO0);
  loraOk = LoRa.begin(LORA_FREQ);
  if (loraOk) {
    LoRa.setSpreadingFactor(LORA_SF);
    LoRa.setSignalBandwidth(LORA_BW);
    LoRa.setCodingRate4(LORA_CR);
    LoRa.setPreambleLength(LORA_PREAMBLE);
    LoRa.setSyncWord(LORA_SYNCWORD);
    LoRa.enableCrc();
    Serial.println("✓ LoRa siap (SF12, BW125k, CRC on)");
  } else {
    Serial.println("✗ LoRa tidak terdeteksi — receiver/LCD tidak akan menerima data");
  }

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
    Serial.println(" GAGAL (sensor & LoRa tetap jalan; data tidak sampai ke dashboard)");
  }

  xTaskCreatePinnedToCore(taskRelay, "Relay", 2048, NULL, 1, NULL, 1);

  Serial.println("=== Siap ===\n");
}

// ══════════════════════════════════════════════════════════════════
//  LOOP
// ══════════════════════════════════════════════════════════════════
void loop() {
  static uint32_t tSensor = 0, tLora = 0, tBackend = 0;
  uint32_t now = millis();

  if (now - tSensor  >= SENSOR_INTERVAL_MS)  { tSensor  = now; bacaSensor(); }
  if (now - tLora    >= LORA_INTERVAL_MS)    { tLora    = now; kirimLoRa(); }
  if (now - tBackend >= BACKEND_INTERVAL_MS) { tBackend = now; kirimKeBackend(); }

  delay(10);
}
