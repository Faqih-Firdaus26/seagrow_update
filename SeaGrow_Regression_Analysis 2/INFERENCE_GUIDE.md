# 🔮 SeaGrow Model Inference Guide

## Panduan Lengkap Implementasi Model untuk Production

**Kelompok 21.15 - Universitas Singaperbangsa Karawang**

---

## 📚 Table of Contents

1. [Overview](#overview)
2. [Files & Dependencies](#files--dependencies)
3. [Python Inference](#python-inference)
4. [ESP32/Arduino Implementation](#esp32arduino-implementation)
5. [API Reference](#api-reference)
6. [Performance Metrics](#performance-metrics)
7. [Troubleshooting](#troubleshooting)

---

## 🎯 Overview

Model inference SeaGrow menyediakan kalibrasi real-time untuk tiga sensor utama:

| Sensor | Model | R² Score | MAPE | Status |
|--------|-------|----------|------|--------|
| **Suhu (DS18B20)** | Polynomial Degree 4 | 0.629 | 0.34% | ✓ Ready |
| **Salinitas** | Polynomial Degree 4 | 0.998 | 9.38% | ✅ Excellent |
| **pH (PH4502C)** | Polynomial Degree 2 | 0.979 | 2.52% | ✅ Excellent |

**Fitur Utama:**
- ✅ Real-time calibration
- ✅ MLR cross-validation untuk pH
- ✅ Range validation untuk semua sensor
- ✅ ESP32/Arduino compatible
- ✅ Production-ready code

---

## 📦 Files & Dependencies

### Generated Files

```
SeaGrow_Regression_Analysis/
│
├── 🔧 MODEL FILES:
│   ├── trained_models.pkl              # Trained sklearn models (Python)
│   ├── model_coefficients.json         # Coefficients in JSON format
│   └── seagrow_calibration.h           # C header for ESP32/Arduino
│
├── 🐍 PYTHON SCRIPTS:
│   ├── seagrow_inference_final.py      # Production inference class
│   └── extract_model_coefficients.py   # Coefficient extraction utility
│
└── 📊 RESULTS:
    ├── inference_results_final.json    # Detailed inference results
    └── inference_comparison.csv        # Performance comparison table
```

### Dependencies

**Python (≥3.8):**
```bash
pip install numpy pandas scikit-learn scipy pickle
```

**ESP32/Arduino:**
- Arduino IDE atau PlatformIO
- ESP32 board support
- Standard Arduino libraries

---

## 🐍 Python Inference

### Quick Start

```python
from seagrow_inference_final import SeaGrowInference

# Initialize inference engine
inference = SeaGrowInference('trained_models.pkl')

# Process sensor readings
result = inference.process_sensor_data(
    suhu_raw=29.44,        # Temperature in °C
    salinitas_raw=5424,    # Salinity in ppm
    ph_raw=7.24            # pH value
)

# Access calibrated values
print(f"Suhu: {result['suhu']['calibrated']}°C")
print(f"Salinitas: {result['salinitas']['calibrated']} ppm")
print(f"pH: {result['ph']['calibrated']}")

# Check validation
if result['validation']['all_valid']:
    print("✓ All sensors valid!")
else:
    print("⚠ Validation warning!")
```

### Detailed Usage

```python
# Individual sensor calibration
suhu_result = inference.calibrate_suhu(29.44)
print(f"Raw: {suhu_result['raw']}°C")
print(f"Calibrated: {suhu_result['calibrated']}°C")
print(f"Correction: {suhu_result['correction']}°C")

# Salinitas with polynomial correction
sal_result = inference.calibrate_salinitas(5424)
print(f"Calibrated Salinitas: {sal_result['calibrated']} ppm")

# pH with MLR cross-validation
ph_result = inference.calibrate_ph(
    raw_value=7.24,
    suhu_calibrated=29.45,      # Optional
    salinitas_calibrated=5500   # Optional
)
print(f"pH Calibrated: {ph_result['calibrated']}")
print(f"MLR Prediction: {ph_result['mlr_prediction']}")
print(f"Deviation: {ph_result['mlr_deviation']}")
```

### Batch Processing

```python
import pandas as pd

# Load sensor data
df = pd.read_csv('sensor_readings.csv')

results = []
for idx, row in df.iterrows():
    result = inference.process_sensor_data(
        row['suhu'], 
        row['salinitas'], 
        row['ph']
    )
    results.append(result)

# Save to JSON
import json
with open('batch_results.json', 'w') as f:
    json.dump(results, f, indent=2)
```

---

## 🔌 ESP32/Arduino Implementation

### Step 1: Include Header File

```cpp
#include "seagrow_calibration.h"

// Setup
void setup() {
    Serial.begin(115200);
    Serial.println("SeaGrow Calibration System Ready!");
}
```

### Step 2: Read and Calibrate Sensors

```cpp
void loop() {
    // Read raw sensor values
    float suhu_raw = readSuhuSensor();        // Your sensor reading function
    float salinitas_raw = readSalinitasSensor();
    float ph_raw = readPHSensor();
    
    // Calibrate each sensor
    float suhu_cal = calibrate_suhu(suhu_raw);
    float sal_cal = calibrate_salinitas(salinitas_raw);
    float ph_cal = calibrate_ph(ph_raw);
    
    // Cross-validate pH
    float ph_mlr = mlr_validate_ph(suhu_cal, sal_cal);
    
    // Validate all sensors
    bool all_valid = validate_sensors(suhu_cal, sal_cal, ph_cal, ph_mlr);
    
    // Display results
    Serial.println("=== Calibrated Values ===");
    Serial.print("Suhu: "); Serial.print(suhu_cal); Serial.println(" °C");
    Serial.print("Salinitas: "); Serial.print(sal_cal); Serial.println(" ppm");
    Serial.print("pH: "); Serial.print(ph_cal); Serial.println();
    Serial.print("pH MLR: "); Serial.print(ph_mlr); Serial.println();
    Serial.print("Valid: "); Serial.println(all_valid ? "YES" : "NO");
    
    delay(5000);  // Read every 5 seconds
}
```

### Step 3: Integration with IoT Platform

```cpp
#include <WiFi.h>
#include <PubSubClient.h>  // For MQTT
#include "seagrow_calibration.h"

WiFiClient espClient;
PubSubClient mqtt(espClient);

void publishSensorData() {
    // Read and calibrate
    float suhu_raw = readSuhuSensor();
    float sal_raw = readSalinitasSensor();
    float ph_raw = readPHSensor();
    
    float suhu_cal = calibrate_suhu(suhu_raw);
    float sal_cal = calibrate_salinitas(sal_raw);
    float ph_cal = calibrate_ph(ph_raw);
    float ph_mlr = mlr_validate_ph(suhu_cal, sal_cal);
    
    // Create JSON payload
    String payload = "{";
    payload += "\"suhu\":" + String(suhu_cal, 2) + ",";
    payload += "\"salinitas\":" + String(sal_cal, 2) + ",";
    payload += "\"ph\":" + String(ph_cal, 2) + ",";
    payload += "\"ph_mlr\":" + String(ph_mlr, 2) + ",";
    payload += "\"valid\":" + String(validate_sensors(suhu_cal, sal_cal, ph_cal, ph_mlr));
    payload += "}";
    
    // Publish to MQTT
    mqtt.publish("seagrow/sensor/data", payload.c_str());
}

void loop() {
    publishSensorData();
    delay(60000);  // Every minute
}
```

### Complete Arduino Example

```cpp
/**
 * SeaGrow Sensor Calibration - Complete Example
 * Kelompok 21.15
 */

#include "seagrow_calibration.h"

// Sensor Pins
#define SUHU_PIN 4
#define SALINITAS_PIN 34
#define PH_PIN 35

// Sensor reading functions
float readSuhuSensor() {
    // Your DS18B20 reading code
    // Return temperature in °C
    return 29.44;  // Example
}

float readSalinitasSensor() {
    // Your salinity sensor reading code
    // Return raw ADC value or ppm
    return 5424;  // Example
}

float readPHSensor() {
    // Your PH4502C reading code
    // Return pH value
    return 7.24;  // Example
}

void setup() {
    Serial.begin(115200);
    
    // Initialize sensors
    pinMode(SALINITAS_PIN, INPUT);
    pinMode(PH_PIN, INPUT);
    
    Serial.println("=================================");
    Serial.println("SeaGrow Calibration System");
    Serial.println("Kelompok 21.15 - UNSIKA");
    Serial.println("=================================\n");
}

void loop() {
    unsigned long startTime = millis();
    
    // Step 1: Read raw sensors
    Serial.println("Reading sensors...");
    float suhu_raw = readSuhuSensor();
    float sal_raw = readSalinitasSensor();
    float ph_raw = readPHSensor();
    
    Serial.println("\nRaw Values:");
    Serial.printf("  Suhu: %.2f °C\n", suhu_raw);
    Serial.printf("  Salinitas: %.2f ppm\n", sal_raw);
    Serial.printf("  pH: %.2f\n", ph_raw);
    
    // Step 2: Calibrate
    float suhu_cal = calibrate_suhu(suhu_raw);
    float sal_cal = calibrate_salinitas(sal_raw);
    float ph_cal = calibrate_ph(ph_raw);
    
    Serial.println("\nCalibrated Values:");
    Serial.printf("  Suhu: %.2f °C (Δ%.4f)\n", suhu_cal, suhu_cal - suhu_raw);
    Serial.printf("  Salinitas: %.2f ppm (Δ%.2f)\n", sal_cal, sal_cal - sal_raw);
    Serial.printf("  pH: %.2f (Δ%.4f)\n", ph_cal, ph_cal - ph_raw);
    
    // Step 3: Cross-validate pH
    float ph_mlr = mlr_validate_ph(suhu_cal, sal_cal);
    float ph_deviation = abs(ph_cal - ph_mlr);
    
    Serial.println("\nCross-Validation:");
    Serial.printf("  pH MLR: %.2f\n", ph_mlr);
    Serial.printf("  Deviation: %.4f\n", ph_deviation);
    
    // Step 4: Validate
    bool all_valid = validate_sensors(suhu_cal, sal_cal, ph_cal, ph_mlr);
    
    Serial.println("\nValidation:");
    Serial.printf("  Suhu: %s (%.1f - %.1f °C)\n", 
                  (suhu_cal >= SUHU_MIN && suhu_cal <= SUHU_MAX) ? "✓" : "✗",
                  SUHU_MIN, SUHU_MAX);
    Serial.printf("  Salinitas: %s (%.0f - %.0f ppm)\n",
                  (sal_cal >= SALINITAS_MIN && sal_cal <= SALINITAS_MAX) ? "✓" : "✗",
                  SALINITAS_MIN, SALINITAS_MAX);
    Serial.printf("  pH: %s (%.1f - %.1f)\n",
                  (ph_cal >= PH_MIN && ph_cal <= PH_MAX) ? "✓" : "✗",
                  PH_MIN, PH_MAX);
    Serial.printf("  MLR: %s (deviation < %.1f)\n",
                  (ph_deviation <= PH_MLR_DEVIATION_THRESHOLD) ? "✓" : "✗",
                  PH_MLR_DEVIATION_THRESHOLD);
    Serial.printf("  Overall: %s\n", all_valid ? "✓ VALID" : "✗ WARNING");
    
    unsigned long duration = millis() - startTime;
    Serial.printf("\nExecution time: %lu ms\n", duration);
    Serial.println("=================================\n");
    
    delay(10000);  // Read every 10 seconds
}
```

---

## 📖 API Reference

### Python Class: `SeaGrowInference`

#### Constructor

```python
SeaGrowInference(model_path='trained_models.pkl')
```

**Parameters:**
- `model_path` (str): Path to trained models pickle file

#### Methods

##### `calibrate_suhu(raw_value)`

Kalibrasi sensor suhu DS18B20.

**Parameters:**
- `raw_value` (float): Raw temperature reading (°C)

**Returns:**
```python
{
    'raw': float,          # Raw reading
    'calibrated': float,   # Calibrated value
    'correction': float,   # Applied correction
    'unit': str           # '°C'
}
```

##### `calibrate_salinitas(raw_value)`

Kalibrasi sensor salinitas.

**Parameters:**
- `raw_value` (float): Raw salinity reading (ppm)

**Returns:**
```python
{
    'raw': float,
    'calibrated': float,
    'correction': float,
    'unit': str           # 'ppm'
}
```

##### `calibrate_ph(raw_value, suhu_calibrated=None, salinitas_calibrated=None)`

Kalibrasi sensor pH dengan optional cross-validation.

**Parameters:**
- `raw_value` (float): Raw pH reading
- `suhu_calibrated` (float, optional): Calibrated temperature for MLR
- `salinitas_calibrated` (float, optional): Calibrated salinity for MLR

**Returns:**
```python
{
    'raw': float,
    'calibrated': float,
    'correction': float,
    'unit': str,                    # 'pH'
    'mlr_prediction': float,        # If cross-validation enabled
    'mlr_deviation': float,         # If cross-validation enabled
    'mlr_warning': bool            # If cross-validation enabled
}
```

##### `process_sensor_data(suhu_raw, salinitas_raw, ph_raw)`

Process semua sensor sekaligus dengan validasi lengkap.

**Parameters:**
- `suhu_raw` (float): Raw temperature
- `salinitas_raw` (float): Raw salinity
- `ph_raw` (float): Raw pH

**Returns:**
```python
{
    'timestamp': str,
    'suhu': dict,
    'salinitas': dict,
    'ph': dict,
    'validation': {
        'suhu_valid': bool,
        'salinitas_valid': bool,
        'ph_valid': bool,
        'mlr_valid': bool,
        'all_valid': bool
    }
}
```

##### `export_for_esp32(output_file='seagrow_calibration.h')`

Export model ke C header file untuk ESP32.

**Parameters:**
- `output_file` (str): Output filename

**Returns:**
- str: Path to generated file

---

### C/C++ Functions (ESP32/Arduino)

#### `float calibrate_suhu(float raw_value)`

Kalibrasi sensor suhu.

**Parameters:**
- `raw_value`: Raw temperature reading

**Returns:**
- Calibrated temperature (°C)

#### `float calibrate_salinitas(float raw_value)`

Kalibrasi sensor salinitas.

**Parameters:**
- `raw_value`: Raw salinity reading

**Returns:**
- Calibrated salinity (ppm), clamped to ≥0

#### `float calibrate_ph(float raw_value)`

Kalibrasi sensor pH.

**Parameters:**
- `raw_value`: Raw pH reading

**Returns:**
- Calibrated pH value

#### `float mlr_validate_ph(float suhu_calibrated, float salinitas_calibrated)`

Cross-validate pH menggunakan MLR model.

**Parameters:**
- `suhu_calibrated`: Calibrated temperature
- `salinitas_calibrated`: Calibrated salinity

**Returns:**
- Predicted pH value

#### `bool validate_sensors(float suhu, float salinitas, float ph, float ph_mlr)`

Validate semua sensor terhadap threshold.

**Parameters:**
- `suhu`: Calibrated temperature
- `salinitas`: Calibrated salinity
- `ph`: Calibrated pH
- `ph_mlr`: MLR predicted pH

**Returns:**
- `true` jika semua valid, `false` otherwise

---

## 📊 Performance Metrics

### Model Performance (dari testing)

| Metric | Suhu | Salinitas | pH |
|--------|------|-----------|-----|
| **Mean Absolute Error** | 0.13°C | 7127 ppm | 0.65 |
| **Max Error** | 0.39°C | 13283 ppm | 1.97 |
| **Min Error** | 0.03°C | 212 ppm | 0.11 |
| **R² Score** | 0.629 | 0.998 | 0.979 |
| **MAPE** | 0.34% | 9.38% | 2.52% |

### Validation Thresholds

```cpp
// Temperature (°C)
#define SUHU_MIN 27.0f
#define SUHU_MAX 32.0f

// Salinity (ppm)
#define SALINITAS_MIN 100.0f
#define SALINITAS_MAX 25000.0f

// pH
#define PH_MIN 3.0f
#define PH_MAX 11.0f

// MLR cross-validation
#define PH_MLR_DEVIATION_THRESHOLD 0.5f
```

---

## 🔧 Troubleshooting

### Python Issues

**Problem:** `ModuleNotFoundError: No module named 'sklearn'`

**Solution:**
```bash
pip install scikit-learn
```

**Problem:** `FileNotFoundError: trained_models.pkl`

**Solution:**
```python
# Pastikan file ada di direktori yang benar
import os
print(os.path.exists('trained_models.pkl'))

# Atau gunakan absolute path
inference = SeaGrowInference('/full/path/to/trained_models.pkl')
```

**Problem:** Hasil kalibrasi tidak realistis

**Solution:**
- Cek range input sensor (harus dalam range training data)
- Suhu: 29.0 - 29.7°C
- Salinitas: 68 - 21757 ppm
- pH: 5.29 - 9.60

### ESP32/Arduino Issues

**Problem:** Compilation error: `'max' was not declared`

**Solution:**
```cpp
// Ganti max() dengan fmax()
float result = fmax(0.0f, calibrated_value);

// Atau define macro
#ifndef max
#define max(a,b) ((a)>(b)?(a):(b))
#endif
```

**Problem:** Stack overflow atau crash

**Solution:**
```cpp
// Kurangi ukuran polynomial computation
// Atau increase stack size di platformio.ini:
[env:esp32]
build_flags = 
    -DCONFIG_ARDUINO_LOOP_STACK_SIZE=16384
```

**Problem:** Nilai calibrated tidak masuk akal

**Solution:**
- Pastikan sensor reading sudah dalam unit yang benar
- Cek koneksi sensor dan power supply
- Validasi dengan serial monitor

---

## 📞 Support & Contact

**Tim Pengembang:**
- Muhammad Faqih Al Firdaus
- Rafli Alfian
- Alif Ramadhan

**Pembimbing:**
- Ulinnuha Latifa S.T., M.T.
- Reni Rahmadewi. S.T., M.T.

**Institusi:**
Program Studi Teknik Elektro  
Fakultas Teknik  
Universitas Singaperbangsa Karawang

Website: elektro.ft.unsika.ac.id  
Email: teknik.elektro@ft.unsika.ac.id

---

**© 2025 Kelompok 21.15 - SeaGrow Project**

*"Enhancing Gracilaria Sp. Seaweed Cultivation through IoT"*
