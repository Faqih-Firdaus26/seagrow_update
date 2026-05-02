# Analisis Regresi Data Sensor SeaGrow

## 🌊 Proyek: SeaGrow - Sistem Monitoring Budidaya Rumput Laut Gracilaria Sp.

**Kelompok:** 21.15  
**Universitas:** Universitas Singaperbangsa Karawang  
**Program Studi:** Teknik Elektro

---

## 📋 Deskripsi

Repository ini berisi analisis regresi lengkap untuk data sensor suhu, salinitas, dan pH dari sistem monitoring SeaGrow berbasis IoT. Analisis mencakup dua metode regresi:

1. **Polynomial Regression** - Memodelkan hubungan non-linear antara nilai sensor dan nilai aktual
2. **Multi-Linear Regression** - Memodelkan hubungan antar variabel sensor

## 📊 Dataset

Data diambil dari dokumen pengujian sistem SeaGrow (E5_Kelompok_21.15.docx.pdf):

### 1. Data Sensor Suhu (30 pengukuran)
- **Sensor DS18B20**
- Rentang: 29.12°C - 29.62°C
- Rata-rata Sensor: 29.35°C
- Rata-rata Aktual: 29.37°C

### 2. Data Sensor Salinitas (30 sampel)
- Rentang Aktual: 256 - 21,900 ppm
- Rentang Terukur: 68 - 21,757 ppm
- Rata-rata Aktual: 6,680.03 ppm
- Rata-rata Terukur: 11,217.00 ppm

### 3. Data Sensor pH (5 sampel)
- **Sensor PH4502C**
- Rentang Aktual: 4.0 - 10.0
- Rentang Terukur: 5.29 - 9.60
- Rata-rata Aktual: 7.41
- Rata-rata Terukur: 7.66

---

## 📁 Struktur File

```
SeaGrow_Regression_Analysis/
│
├── 📓 SeaGrow_Regression_Analysis.ipynb    # Jupyter Notebook lengkap dengan analisis
├── 🐍 regression_analysis.py                # Script Python untuk analisis
│
├── 📊 VISUALISASI (PNG):
│   ├── polynomial_regression_analysis.png       # Visualisasi Polynomial Regression
│   ├── multi_linear_regression_analysis.png     # Visualisasi Multi-Linear Regression
│   ├── model_performance_comparison.png         # Perbandingan Performa Model
│   └── mlr_feature_coefficients.png             # Feature Importance MLR
│
├── 📈 HASIL EVALUASI (CSV):
│   ├── polynomial_regression_results.csv        # Metrik evaluasi Polynomial Regression
│   ├── multi_linear_regression_results.csv      # Metrik evaluasi Multi-Linear Regression
│   └── combined_sensor_data.csv                 # Dataset gabungan (30 data points)
│
├── 🔮 PREDIKSI MODEL (CSV):
│   ├── model_predictions_suhu.csv               # Prediksi vs Aktual - Suhu
│   ├── model_predictions_salinitas.csv          # Prediksi vs Aktual - Salinitas
│   └── model_predictions_ph.csv                 # Prediksi vs Aktual - pH
│
└── 📖 README.md                                 # Dokumentasi ini
```

---

## 🎯 Hasil Analisis

### 1️⃣ Polynomial Regression

#### Sensor Suhu
- **Model Terbaik:** Polynomial Degree 4
- **R² Score:** 0.6291
- **MSE:** 0.0188
- **MAE:** 0.1014
- **MAPE:** 0.34%
- **Kesimpulan:** Model cocok untuk kalibrasi sensor dengan akurasi tinggi

#### Sensor Salinitas ⭐
- **Model Terbaik:** Polynomial Degree 4
- **R² Score:** 0.9978 ✨
- **MSE:** 97,848.36
- **MAE:** 230.79
- **MAPE:** 9.38%
- **Kesimpulan:** Performa EXCELLENT! Sangat cocok untuk koreksi pembacaan sensor

#### Sensor pH ⭐
- **Model Terbaik:** Polynomial Degree 2
- **R² Score:** 0.9789 ✨
- **MSE:** 0.0564
- **MAE:** 0.2045
- **MAPE:** 2.52%
- **Kesimpulan:** Performa sangat baik, optimal untuk kalibrasi sensor pH

### 2️⃣ Multi-Linear Regression

#### Model 1: Prediksi Suhu dari Salinitas dan pH
- **R² Test:** 0.2075
- **MAPE Test:** 0.44%
- **Persamaan:** `Suhu = 29.3634 + 0.0284*Salinitas - 0.0820*pH`
- **Kesimpulan:** Korelasi rendah, suhu tidak tergantung kuat pada salinitas dan pH

#### Model 2: Prediksi Salinitas dari Suhu dan pH
- **R² Test:** 0.4679
- **MAPE Test:** 22.77%
- **Persamaan:** `Salinitas = 10969.09 - 955.88*Suhu + 5987.33*pH`
- **Kesimpulan:** Korelasi moderat

#### Model 3: Prediksi pH dari Suhu dan Salinitas ⭐
- **R² Test:** 0.8432 ✨
- **MAPE Test:** 4.14%
- **Persamaan:** `pH = 7.8078 - 0.2353*Suhu + 0.0000000012*Salinitas`
- **Kesimpulan:** Performa BAIK! Model dapat digunakan untuk estimasi pH

---

## 📊 Metrik Evaluasi

Setiap model dievaluasi menggunakan:

| Metrik | Deskripsi | Interpretasi |
|--------|-----------|--------------|
| **MSE** | Mean Squared Error | Semakin kecil semakin baik |
| **RMSE** | Root Mean Squared Error | Dalam satuan yang sama dengan target |
| **MAE** | Mean Absolute Error | Rata-rata error absolut |
| **R²** | Coefficient of Determination | 0-1, semakin mendekati 1 semakin baik |
| **MAPE** | Mean Absolute Percentage Error | Persentase error, semakin kecil semakin baik |

---

## 🚀 Cara Menggunakan

### 1. Melihat Hasil Analisis (Jupyter Notebook)
```bash
jupyter notebook SeaGrow_Regression_Analysis.ipynb
```

### 2. Menjalankan Script Python
```bash
python regression_analysis.py
```

### 3. Membaca Hasil CSV
Buka file CSV menggunakan:
- Microsoft Excel
- Google Sheets
- Python Pandas
- Aplikasi spreadsheet lainnya

---

## 💡 Rekomendasi Implementasi

### 1. Auto-Calibration System
Implementasikan model polynomial regression dalam firmware ESP32 untuk:
- **Sensor Salinitas:** Koreksi otomatis menggunakan polynomial degree 4
- **Sensor pH:** Koreksi otomatis menggunakan polynomial degree 2
- **Sensor Suhu:** Kalibrasi berkala dengan polynomial degree 4

### 2. Predictive Maintenance
Gunakan model MLR pH untuk:
- Estimasi pH berdasarkan suhu dan salinitas
- Validasi silang dengan pembacaan sensor langsung
- Deteksi anomali jika perbedaan terlalu besar

### 3. Data Validation
- Bandingkan prediksi model dengan pembacaan sensor real-time
- Trigger alarm jika deviasi > threshold (misalnya MAPE > 10%)
- Log data untuk analisis historis

### 4. Model Update
- Lakukan re-training model setiap 3-6 bulan dengan data baru
- Update koefisien polynomial dalam firmware
- Validasi performa model dengan data test set baru

---

## 📈 Grafik dan Visualisasi

### 1. Polynomial Regression Analysis
![Polynomial Regression](polynomial_regression_analysis.png)
- Scatter plot data aktual
- Kurva fitting polynomial
- Residual plot untuk validasi

### 2. Multi-Linear Regression Analysis
![Multi-Linear Regression](multi_linear_regression_analysis.png)
- Actual vs Predicted scatter plots
- Perfect prediction line
- Residual analysis

### 3. Model Performance Comparison
![Performance Comparison](model_performance_comparison.png)
- Bar charts untuk setiap metrik
- Perbandingan antar sensor
- Visual comparison untuk interpretasi cepat

### 4. Feature Importance (MLR)
![Feature Coefficients](mlr_feature_coefficients.png)
- Horizontal bar charts
- Koefisien untuk setiap feature
- Relative importance visualization

---

## 🔬 Metodologi

### Data Preprocessing
1. **Loading:** Data diambil dari PDF menggunakan ekstraksi manual
2. **Cleaning:** Tidak ada missing values dalam dataset
3. **Normalization:** Data pH diinterpolasi dari 5 ke 30 sampel menggunakan cubic interpolation
4. **Standardization:** StandardScaler untuk Multi-Linear Regression

### Model Training
1. **Train-Test Split:** 80-20 split dengan random_state=42
2. **Cross-Validation:** Tidak dilakukan karena dataset kecil
3. **Hyperparameter Tuning:** Testing polynomial degrees 1-4
4. **Model Selection:** Berdasarkan R² score pada test set

### Evaluation
- Multiple metrics untuk comprehensive evaluation
- Residual analysis untuk validasi assumptions
- Visual inspection untuk pattern detection

---

## 🛠️ Dependencies

```python
numpy >= 1.21.0
pandas >= 1.3.0
matplotlib >= 3.4.0
seaborn >= 0.11.0
scikit-learn >= 0.24.0
scipy >= 1.7.0
```

---

## 📝 Catatan Penting

1. **Dataset Size:** Data pH hanya 5 sampel, sehingga dilakukan interpolasi untuk analisis MLR
2. **Overfitting Risk:** Polynomial degree tinggi berisiko overfitting, monitor dengan validation
3. **Domain Knowledge:** Model harus divalidasi dengan pengetahuan domain budidaya rumput laut
4. **Real-time Implementation:** Perhatikan computational cost saat implementasi di ESP32

---

## 🎓 Referensi

1. Document E5_Kelompok_21.15.docx.pdf - Data Pengujian Sensor SeaGrow
2. Scikit-learn Documentation - Model Evaluation Metrics
3. Polynomial Regression Theory - Applied Machine Learning

---

## 👥 Tim Pengembang

**Kelompok 21.15**
- Muhammad Faqih Al Firdaus
- Rafli Alfian
- Alif Ramadhan

**Pembimbing:**
- Ulinnuha Latifa S.T., M.T. (Main Supervisor)
- Reni Rahmadewi. S.T., M.T. (Assistant Supervisor)

---

## 📧 Kontak

**Program Studi Teknik Elektro**  
Fakultas Teknik  
Universitas Singaperbangsa Karawang  
Website: elektro.ft.unsika.ac.id  
Email: teknik.elektro@ft.unsika.ac.id

---

## 📄 Lisensi

Proyek ini dibuat untuk keperluan akademik Proyek Akhir (Capstone Design) Program Studi Teknik Elektro, Universitas Singaperbangsa Karawang.

---

**© 2025 SeaGrow Project - Kelompok 21.15**

*"Enhancing Gracilaria Sp. Seaweed Cultivation through IoT-based Environmental Monitoring"*
