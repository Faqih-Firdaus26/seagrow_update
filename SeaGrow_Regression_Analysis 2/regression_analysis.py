"""
Analisis Regresi untuk Data Sensor SeaGrow
- Polynomial Regression
- Multi-Linear Regression
Evaluasi: MSE, MAE, R2, MAPE
"""

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LinearRegression
from sklearn.preprocessing import PolynomialFeatures, StandardScaler
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score
import warnings
warnings.filterwarnings('ignore')

# Set style untuk visualisasi
plt.style.use('seaborn-v0_8-darkgrid')
sns.set_palette("husl")

# ============================================================================
# DATA PREPARATION
# ============================================================================

# Data Suhu (30 pengukuran)
data_suhu = {
    'No': list(range(1, 31)),
    'Sensor_C': [29.56, 29.56, 29.44, 29.44, 29.5, 29.31, 29.5, 29.44, 29.44, 29.31,
                 29.62, 29.5, 29.44, 29.44, 29.25, 29.25, 29.31, 29.37, 29.19, 29.19,
                 29.19, 29.12, 29.12, 29.25, 29.25, 29.25, 29.31, 29.25, 29.31, 29.44],
    'Nilai_Aktual_C': [29.5, 29.5, 29.3, 29.4, 29.5, 29.3, 29.4, 29.5, 29.5, 29.8,
                       29.9, 29.7, 29.7, 29.4, 29.0, 29.4, 29.3, 29.3, 29.1, 29.0,
                       29.0, 29.1, 29.1, 29.2, 29.3, 29.5, 29.5, 29.2, 29.4, 29.4]
}

# Data Salinitas (30 sampel)
data_salinitas = {
    'No': list(range(1, 31)),
    'Nilai_Aktual_ppm': [256, 420, 692, 912, 920, 967, 1882, 2242, 2742, 3407,
                         2628, 3480, 4357, 4452, 5271, 7278, 7222, 7111, 7389, 6667,
                         8688, 9143, 8875, 9500, 11200, 10200, 14000, 16800, 19800, 21900],
    'Nilai_Terukur_mean': [68, 383, 1091, 1919, 1969, 2452, 3623, 5424, 6057, 8359,
                           5833, 9013, 10352, 10510, 12326, 15249, 15064, 14864, 15642, 13710,
                           16722, 17300, 16913, 17534, 18003, 17866, 18282, 18749, 19476, 21757]
}

# Data pH (5 sampel)
data_ph = {
    'No': list(range(1, 6)),
    'Nilai_Aktual': [4.0, 6.86, 7.0, 9.18, 10.0],
    'Nilai_Terukur_mean': [5.29, 6.77, 7.24, 9.40, 9.60]
}

# Buat DataFrame
df_suhu = pd.DataFrame(data_suhu)
df_salinitas = pd.DataFrame(data_salinitas)
df_ph = pd.DataFrame(data_ph)

print("="*80)
print("DATA SENSOR SEAGROW - SISTEM MONITORING BUDIDAYA RUMPUT LAUT")
print("="*80)
print("\n1. DATA SUHU (30 pengukuran)")
print(df_suhu.head(10))
print(f"\nRata-rata Sensor: {df_suhu['Sensor_C'].mean():.2f}°C")
print(f"Rata-rata Aktual: {df_suhu['Nilai_Aktual_C'].mean():.2f}°C")

print("\n2. DATA SALINITAS (30 sampel)")
print(df_salinitas.head(10))
print(f"\nRata-rata Aktual: {df_salinitas['Nilai_Aktual_ppm'].mean():.2f} ppm")
print(f"Rata-rata Terukur: {df_salinitas['Nilai_Terukur_mean'].mean():.2f} ppm")

print("\n3. DATA pH (5 sampel)")
print(df_ph)
print(f"\nRata-rata Aktual: {df_ph['Nilai_Aktual'].mean():.2f}")
print(f"Rata-rata Terukur: {df_ph['Nilai_Terukur_mean'].mean():.2f}")

# ============================================================================
# NORMALISASI DATA - Gabungkan semua data dalam satu kesatuan
# ============================================================================

# Normalize data ke range [0, 1] untuk memudahkan analisis
def normalize_data(df, x_col, y_col):
    """Normalisasi data ke range [0, 1]"""
    x = df[x_col].values.reshape(-1, 1)
    y = df[y_col].values
    
    x_min, x_max = x.min(), x.max()
    y_min, y_max = y.min(), y.max()
    
    x_norm = (x - x_min) / (x_max - x_min)
    y_norm = (y - y_min) / (y_max - y_min)
    
    return x, y, x_norm, y_norm, (x_min, x_max, y_min, y_max)

# ============================================================================
# FUNGSI EVALUASI MODEL
# ============================================================================

def evaluate_model(y_true, y_pred, model_name="Model"):
    """Hitung metrik evaluasi: MSE, MAE, R2, MAPE"""
    mse = mean_squared_error(y_true, y_pred)
    mae = mean_absolute_error(y_true, y_pred)
    r2 = r2_score(y_true, y_pred)
    
    # MAPE (Mean Absolute Percentage Error)
    # Hindari pembagian dengan nol
    mask = y_true != 0
    mape = np.mean(np.abs((y_true[mask] - y_pred[mask]) / y_true[mask])) * 100
    
    rmse = np.sqrt(mse)
    
    results = {
        'Model': model_name,
        'MSE': mse,
        'RMSE': rmse,
        'MAE': mae,
        'R2': r2,
        'MAPE': mape
    }
    
    return results

# ============================================================================
# MODEL 1: POLYNOMIAL REGRESSION untuk setiap sensor
# ============================================================================

print("\n" + "="*80)
print("POLYNOMIAL REGRESSION ANALYSIS")
print("="*80)

polynomial_results = []

# 1. Polynomial Regression untuk SUHU
print("\n1. POLYNOMIAL REGRESSION - SENSOR SUHU")
print("-" * 80)

X_suhu = df_suhu['Sensor_C'].values.reshape(-1, 1)
y_suhu = df_suhu['Nilai_Aktual_C'].values

# Split data
X_train_suhu, X_test_suhu, y_train_suhu, y_test_suhu = train_test_split(
    X_suhu, y_suhu, test_size=0.2, random_state=42
)

# Uji berbagai derajat polynomial
degrees = [1, 2, 3, 4]
best_degree_suhu = 1
best_r2_suhu = -np.inf
results_by_degree_suhu = []

for degree in degrees:
    poly = PolynomialFeatures(degree=degree)
    X_train_poly = poly.fit_transform(X_train_suhu)
    X_test_poly = poly.transform(X_test_suhu)
    
    model = LinearRegression()
    model.fit(X_train_poly, y_train_suhu)
    
    y_pred_train = model.predict(X_train_poly)
    y_pred_test = model.predict(X_test_poly)
    
    train_results = evaluate_model(y_train_suhu, y_pred_train, f"Poly Degree {degree} (Train)")
    test_results = evaluate_model(y_test_suhu, y_pred_test, f"Poly Degree {degree} (Test)")
    
    results_by_degree_suhu.append((degree, train_results, test_results))
    
    print(f"\nDegree {degree}:")
    print(f"  Train - R²: {train_results['R2']:.4f}, MSE: {train_results['MSE']:.6f}, MAE: {train_results['MAE']:.4f}, MAPE: {train_results['MAPE']:.2f}%")
    print(f"  Test  - R²: {test_results['R2']:.4f}, MSE: {test_results['MSE']:.6f}, MAE: {test_results['MAE']:.4f}, MAPE: {test_results['MAPE']:.2f}%")
    
    if test_results['R2'] > best_r2_suhu:
        best_r2_suhu = test_results['R2']
        best_degree_suhu = degree

print(f"\nBest Polynomial Degree untuk SUHU: {best_degree_suhu} (R² = {best_r2_suhu:.4f})")

# Fit model terbaik dengan semua data
poly_best_suhu = PolynomialFeatures(degree=best_degree_suhu)
X_poly_suhu = poly_best_suhu.fit_transform(X_suhu)
model_suhu = LinearRegression()
model_suhu.fit(X_poly_suhu, y_suhu)
y_pred_suhu = model_suhu.predict(X_poly_suhu)

results_suhu_poly = evaluate_model(y_suhu, y_pred_suhu, f"Suhu - Polynomial (Degree {best_degree_suhu})")
polynomial_results.append(results_suhu_poly)

# 2. Polynomial Regression untuk SALINITAS
print("\n2. POLYNOMIAL REGRESSION - SENSOR SALINITAS")
print("-" * 80)

X_salinitas = df_salinitas['Nilai_Aktual_ppm'].values.reshape(-1, 1)
y_salinitas = df_salinitas['Nilai_Terukur_mean'].values

X_train_sal, X_test_sal, y_train_sal, y_test_sal = train_test_split(
    X_salinitas, y_salinitas, test_size=0.2, random_state=42
)

best_degree_sal = 1
best_r2_sal = -np.inf
results_by_degree_sal = []

for degree in degrees:
    poly = PolynomialFeatures(degree=degree)
    X_train_poly = poly.fit_transform(X_train_sal)
    X_test_poly = poly.transform(X_test_sal)
    
    model = LinearRegression()
    model.fit(X_train_poly, y_train_sal)
    
    y_pred_train = model.predict(X_train_poly)
    y_pred_test = model.predict(X_test_poly)
    
    train_results = evaluate_model(y_train_sal, y_pred_train, f"Poly Degree {degree} (Train)")
    test_results = evaluate_model(y_test_sal, y_pred_test, f"Poly Degree {degree} (Test)")
    
    results_by_degree_sal.append((degree, train_results, test_results))
    
    print(f"\nDegree {degree}:")
    print(f"  Train - R²: {train_results['R2']:.4f}, MSE: {train_results['MSE']:.2f}, MAE: {train_results['MAE']:.2f}, MAPE: {train_results['MAPE']:.2f}%")
    print(f"  Test  - R²: {test_results['R2']:.4f}, MSE: {test_results['MSE']:.2f}, MAE: {test_results['MAE']:.2f}, MAPE: {test_results['MAPE']:.2f}%")
    
    if test_results['R2'] > best_r2_sal:
        best_r2_sal = test_results['R2']
        best_degree_sal = degree

print(f"\nBest Polynomial Degree untuk SALINITAS: {best_degree_sal} (R² = {best_r2_sal:.4f})")

# Fit model terbaik dengan semua data
poly_best_sal = PolynomialFeatures(degree=best_degree_sal)
X_poly_sal = poly_best_sal.fit_transform(X_salinitas)
model_sal = LinearRegression()
model_sal.fit(X_poly_sal, y_salinitas)
y_pred_sal = model_sal.predict(X_poly_sal)

results_sal_poly = evaluate_model(y_salinitas, y_pred_sal, f"Salinitas - Polynomial (Degree {best_degree_sal})")
polynomial_results.append(results_sal_poly)

# 3. Polynomial Regression untuk pH
print("\n3. POLYNOMIAL REGRESSION - SENSOR pH")
print("-" * 80)

X_ph = df_ph['Nilai_Aktual'].values.reshape(-1, 1)
y_ph = df_ph['Nilai_Terukur_mean'].values

# Karena data pH hanya 5 sampel, kita tidak split data
best_degree_ph = 2  # Default untuk data kecil
results_by_degree_ph = []

for degree in [1, 2]:  # Batasi degree untuk data kecil
    poly = PolynomialFeatures(degree=degree)
    X_poly = poly.fit_transform(X_ph)
    
    model = LinearRegression()
    model.fit(X_poly, y_ph)
    
    y_pred = model.predict(X_poly)
    
    results = evaluate_model(y_ph, y_pred, f"Poly Degree {degree}")
    results_by_degree_ph.append((degree, results))
    
    print(f"\nDegree {degree}:")
    print(f"  R²: {results['R2']:.4f}, MSE: {results['MSE']:.6f}, MAE: {results['MAE']:.4f}, MAPE: {results['MAPE']:.2f}%")
    
    if degree == 2:
        best_degree_ph = degree

print(f"\nBest Polynomial Degree untuk pH: {best_degree_ph}")

# Fit model terbaik
poly_best_ph = PolynomialFeatures(degree=best_degree_ph)
X_poly_ph = poly_best_ph.fit_transform(X_ph)
model_ph = LinearRegression()
model_ph.fit(X_poly_ph, y_ph)
y_pred_ph = model_ph.predict(X_poly_ph)

results_ph_poly = evaluate_model(y_ph, y_pred_ph, f"pH - Polynomial (Degree {best_degree_ph})")
polynomial_results.append(results_ph_poly)

# ============================================================================
# MODEL 2: MULTI-LINEAR REGRESSION
# ============================================================================

print("\n" + "="*80)
print("MULTI-LINEAR REGRESSION ANALYSIS")
print("="*80)

# Karena setiap sensor punya jumlah data berbeda, kita perlu membuat dataset gabungan
# Normalisasi setiap sensor ke 30 data points dengan interpolasi

from scipy.interpolate import interp1d

# pH hanya 5 data, interpolasi ke 30 data
f_ph_x = interp1d(np.arange(len(df_ph)), df_ph['Nilai_Aktual'].values, kind='cubic', fill_value='extrapolate')
f_ph_y = interp1d(np.arange(len(df_ph)), df_ph['Nilai_Terukur_mean'].values, kind='cubic', fill_value='extrapolate')

ph_aktual_interp = f_ph_x(np.linspace(0, len(df_ph)-1, 30))
ph_terukur_interp = f_ph_y(np.linspace(0, len(df_ph)-1, 30))

# Buat dataframe gabungan (normalized data)
df_combined = pd.DataFrame({
    'Suhu_Sensor': df_suhu['Sensor_C'].values,
    'Suhu_Aktual': df_suhu['Nilai_Aktual_C'].values,
    'Salinitas_Aktual': df_salinitas['Nilai_Aktual_ppm'].values,
    'Salinitas_Terukur': df_salinitas['Nilai_Terukur_mean'].values,
    'pH_Aktual': ph_aktual_interp,
    'pH_Terukur': ph_terukur_interp
})

print("\nCombined Dataset (30 data points):")
print(df_combined.head(10))
print(f"\nDataset shape: {df_combined.shape}")

# ============================================================================
# Multi-Linear Regression Model 1: Prediksi nilai terukur dari nilai aktual
# ============================================================================

print("\n1. MULTI-LINEAR REGRESSION - Prediksi Nilai Terukur dari Nilai Aktual")
print("-" * 80)

# Features: Suhu_Aktual, Salinitas_Aktual, pH_Aktual
# Target untuk masing-masing: prediksi nilai terukur

# Standardisasi fitur
scaler = StandardScaler()

# Model 1a: Prediksi Suhu Terukur
X_mlr_suhu = df_combined[['Salinitas_Aktual', 'pH_Aktual']].values
y_mlr_suhu = df_combined['Suhu_Aktual'].values

X_mlr_suhu_scaled = scaler.fit_transform(X_mlr_suhu)
X_train_mlr_s, X_test_mlr_s, y_train_mlr_s, y_test_mlr_s = train_test_split(
    X_mlr_suhu_scaled, y_mlr_suhu, test_size=0.2, random_state=42
)

mlr_suhu = LinearRegression()
mlr_suhu.fit(X_train_mlr_s, y_train_mlr_s)
y_pred_train_mlr_s = mlr_suhu.predict(X_train_mlr_s)
y_pred_test_mlr_s = mlr_suhu.predict(X_test_mlr_s)

train_results_mlr_s = evaluate_model(y_train_mlr_s, y_pred_train_mlr_s, "MLR Suhu (Train)")
test_results_mlr_s = evaluate_model(y_test_mlr_s, y_pred_test_mlr_s, "MLR Suhu (Test)")

print("\nModel 1a: Prediksi Suhu dari Salinitas dan pH")
print(f"  Train - R²: {train_results_mlr_s['R2']:.4f}, MSE: {train_results_mlr_s['MSE']:.6f}, MAE: {train_results_mlr_s['MAE']:.4f}, MAPE: {train_results_mlr_s['MAPE']:.2f}%")
print(f"  Test  - R²: {test_results_mlr_s['R2']:.4f}, MSE: {test_results_mlr_s['MSE']:.6f}, MAE: {test_results_mlr_s['MAE']:.4f}, MAPE: {test_results_mlr_s['MAPE']:.2f}%")
print(f"  Coefficients: Salinitas={mlr_suhu.coef_[0]:.6f}, pH={mlr_suhu.coef_[1]:.6f}")
print(f"  Intercept: {mlr_suhu.intercept_:.4f}")

# Model 1b: Prediksi Salinitas Terukur
X_mlr_sal = df_combined[['Suhu_Aktual', 'pH_Aktual']].values
y_mlr_sal = df_combined['Salinitas_Terukur'].values

X_mlr_sal_scaled = scaler.fit_transform(X_mlr_sal)
X_train_mlr_sal, X_test_mlr_sal, y_train_mlr_sal, y_test_mlr_sal = train_test_split(
    X_mlr_sal_scaled, y_mlr_sal, test_size=0.2, random_state=42
)

mlr_sal = LinearRegression()
mlr_sal.fit(X_train_mlr_sal, y_train_mlr_sal)
y_pred_train_mlr_sal = mlr_sal.predict(X_train_mlr_sal)
y_pred_test_mlr_sal = mlr_sal.predict(X_test_mlr_sal)

train_results_mlr_sal = evaluate_model(y_train_mlr_sal, y_pred_train_mlr_sal, "MLR Salinitas (Train)")
test_results_mlr_sal = evaluate_model(y_test_mlr_sal, y_pred_test_mlr_sal, "MLR Salinitas (Test)")

print("\nModel 1b: Prediksi Salinitas dari Suhu dan pH")
print(f"  Train - R²: {train_results_mlr_sal['R2']:.4f}, MSE: {train_results_mlr_sal['MSE']:.2f}, MAE: {train_results_mlr_sal['MAE']:.2f}, MAPE: {train_results_mlr_sal['MAPE']:.2f}%")
print(f"  Test  - R²: {test_results_mlr_sal['R2']:.4f}, MSE: {test_results_mlr_sal['MSE']:.2f}, MAE: {test_results_mlr_sal['MAE']:.2f}, MAPE: {test_results_mlr_sal['MAPE']:.2f}%")
print(f"  Coefficients: Suhu={mlr_sal.coef_[0]:.2f}, pH={mlr_sal.coef_[1]:.2f}")
print(f"  Intercept: {mlr_sal.intercept_:.2f}")

# Model 1c: Prediksi pH Terukur
X_mlr_ph = df_combined[['Suhu_Aktual', 'Salinitas_Aktual']].values
y_mlr_ph = df_combined['pH_Terukur'].values

X_mlr_ph_scaled = scaler.fit_transform(X_mlr_ph)
X_train_mlr_ph, X_test_mlr_ph, y_train_mlr_ph, y_test_mlr_ph = train_test_split(
    X_mlr_ph_scaled, y_mlr_ph, test_size=0.2, random_state=42
)

mlr_ph_model = LinearRegression()
mlr_ph_model.fit(X_train_mlr_ph, y_train_mlr_ph)
y_pred_train_mlr_ph = mlr_ph_model.predict(X_train_mlr_ph)
y_pred_test_mlr_ph = mlr_ph_model.predict(X_test_mlr_ph)

train_results_mlr_ph = evaluate_model(y_train_mlr_ph, y_pred_train_mlr_ph, "MLR pH (Train)")
test_results_mlr_ph = evaluate_model(y_test_mlr_ph, y_pred_test_mlr_ph, "MLR pH (Test)")

print("\nModel 1c: Prediksi pH dari Suhu dan Salinitas")
print(f"  Train - R²: {train_results_mlr_ph['R2']:.4f}, MSE: {train_results_mlr_ph['MSE']:.6f}, MAE: {train_results_mlr_ph['MAE']:.4f}, MAPE: {train_results_mlr_ph['MAPE']:.2f}%")
print(f"  Test  - R²: {test_results_mlr_ph['R2']:.4f}, MSE: {test_results_mlr_ph['MSE']:.6f}, MAE: {test_results_mlr_ph['MAE']:.4f}, MAPE: {test_results_mlr_ph['MAPE']:.2f}%")
print(f"  Coefficients: Suhu={mlr_ph_model.coef_[0]:.6f}, Salinitas={mlr_ph_model.coef_[1]:.10f}")
print(f"  Intercept: {mlr_ph_model.intercept_:.4f}")

# ============================================================================
# SUMMARY RESULTS TABLE
# ============================================================================

print("\n" + "="*80)
print("RINGKASAN HASIL EVALUASI MODEL")
print("="*80)

# Buat tabel ringkasan polynomial regression
df_poly_results = pd.DataFrame(polynomial_results)
print("\n1. POLYNOMIAL REGRESSION RESULTS:")
print(df_poly_results.to_string(index=False))

# Buat tabel ringkasan multi-linear regression
mlr_results = [
    train_results_mlr_s,
    test_results_mlr_s,
    train_results_mlr_sal,
    test_results_mlr_sal,
    train_results_mlr_ph,
    test_results_mlr_ph
]
df_mlr_results = pd.DataFrame(mlr_results)
print("\n2. MULTI-LINEAR REGRESSION RESULTS:")
print(df_mlr_results.to_string(index=False))

# ============================================================================
# VISUALISASI
# ============================================================================

# Save hasil untuk visualisasi
print("\n" + "="*80)
print("Membuat visualisasi grafik...")
print("="*80)

# Grafik 1: Polynomial Regression - Suhu
fig, axes = plt.subplots(2, 3, figsize=(18, 12))
fig.suptitle('POLYNOMIAL REGRESSION ANALYSIS - SeaGrow Sensor Data', fontsize=16, fontweight='bold')

# Suhu
ax = axes[0, 0]
ax.scatter(X_suhu, y_suhu, color='blue', alpha=0.6, s=50, label='Data Aktual')
X_plot = np.linspace(X_suhu.min(), X_suhu.max(), 100).reshape(-1, 1)
X_plot_poly = poly_best_suhu.transform(X_plot)
y_plot = model_suhu.predict(X_plot_poly)
ax.plot(X_plot, y_plot, color='red', linewidth=2, label=f'Polynomial Fit (Degree {best_degree_suhu})')
ax.set_xlabel('Sensor Suhu (°C)', fontsize=10)
ax.set_ylabel('Nilai Aktual (°C)', fontsize=10)
ax.set_title(f'Suhu - Polynomial Regression\nR² = {results_suhu_poly["R2"]:.4f}', fontsize=11, fontweight='bold')
ax.legend()
ax.grid(True, alpha=0.3)

# Residual plot - Suhu
ax = axes[1, 0]
residuals_suhu = y_suhu - y_pred_suhu
ax.scatter(y_pred_suhu, residuals_suhu, color='green', alpha=0.6, s=50)
ax.axhline(y=0, color='red', linestyle='--', linewidth=2)
ax.set_xlabel('Predicted Values (°C)', fontsize=10)
ax.set_ylabel('Residuals', fontsize=10)
ax.set_title('Residual Plot - Suhu', fontsize=11, fontweight='bold')
ax.grid(True, alpha=0.3)

# Salinitas
ax = axes[0, 1]
ax.scatter(X_salinitas, y_salinitas, color='orange', alpha=0.6, s=50, label='Data Aktual')
X_plot_sal = np.linspace(X_salinitas.min(), X_salinitas.max(), 100).reshape(-1, 1)
X_plot_sal_poly = poly_best_sal.transform(X_plot_sal)
y_plot_sal = model_sal.predict(X_plot_sal_poly)
ax.plot(X_plot_sal, y_plot_sal, color='red', linewidth=2, label=f'Polynomial Fit (Degree {best_degree_sal})')
ax.set_xlabel('Nilai Aktual (ppm)', fontsize=10)
ax.set_ylabel('Nilai Terukur (ppm)', fontsize=10)
ax.set_title(f'Salinitas - Polynomial Regression\nR² = {results_sal_poly["R2"]:.4f}', fontsize=11, fontweight='bold')
ax.legend()
ax.grid(True, alpha=0.3)

# Residual plot - Salinitas
ax = axes[1, 1]
residuals_sal = y_salinitas - y_pred_sal
ax.scatter(y_pred_sal, residuals_sal, color='purple', alpha=0.6, s=50)
ax.axhline(y=0, color='red', linestyle='--', linewidth=2)
ax.set_xlabel('Predicted Values (ppm)', fontsize=10)
ax.set_ylabel('Residuals', fontsize=10)
ax.set_title('Residual Plot - Salinitas', fontsize=11, fontweight='bold')
ax.grid(True, alpha=0.3)

# pH
ax = axes[0, 2]
ax.scatter(X_ph, y_ph, color='cyan', alpha=0.8, s=80, label='Data Aktual', edgecolors='black', linewidth=1.5)
X_plot_ph = np.linspace(X_ph.min(), X_ph.max(), 100).reshape(-1, 1)
X_plot_ph_poly = poly_best_ph.transform(X_plot_ph)
y_plot_ph = model_ph.predict(X_plot_ph_poly)
ax.plot(X_plot_ph, y_plot_ph, color='red', linewidth=2, label=f'Polynomial Fit (Degree {best_degree_ph})')
ax.set_xlabel('Nilai Aktual pH', fontsize=10)
ax.set_ylabel('Nilai Terukur pH', fontsize=10)
ax.set_title(f'pH - Polynomial Regression\nR² = {results_ph_poly["R2"]:.4f}', fontsize=11, fontweight='bold')
ax.legend()
ax.grid(True, alpha=0.3)

# Residual plot - pH
ax = axes[1, 2]
residuals_ph = y_ph - y_pred_ph
ax.scatter(y_pred_ph, residuals_ph, color='magenta', alpha=0.8, s=80, edgecolors='black', linewidth=1.5)
ax.axhline(y=0, color='red', linestyle='--', linewidth=2)
ax.set_xlabel('Predicted Values pH', fontsize=10)
ax.set_ylabel('Residuals', fontsize=10)
ax.set_title('Residual Plot - pH', fontsize=11, fontweight='bold')
ax.grid(True, alpha=0.3)

plt.tight_layout()
plt.savefig('/home/user/polynomial_regression_analysis.png', dpi=300, bbox_inches='tight')
print("✓ Grafik Polynomial Regression disimpan: polynomial_regression_analysis.png")

# Grafik 2: Multi-Linear Regression
fig, axes = plt.subplots(2, 3, figsize=(18, 12))
fig.suptitle('MULTI-LINEAR REGRESSION ANALYSIS - SeaGrow Sensor Data', fontsize=16, fontweight='bold')

# Prediksi all data untuk visualisasi
y_pred_all_mlr_s = mlr_suhu.predict(X_mlr_suhu_scaled)
y_pred_all_mlr_sal = mlr_sal.predict(X_mlr_sal_scaled)
y_pred_all_mlr_ph = mlr_ph_model.predict(X_mlr_ph_scaled)

# Suhu - Actual vs Predicted
ax = axes[0, 0]
ax.scatter(y_mlr_suhu, y_pred_all_mlr_s, color='blue', alpha=0.6, s=50)
ax.plot([y_mlr_suhu.min(), y_mlr_suhu.max()], [y_mlr_suhu.min(), y_mlr_suhu.max()], 
        'r--', linewidth=2, label='Perfect Prediction')
ax.set_xlabel('Actual Suhu (°C)', fontsize=10)
ax.set_ylabel('Predicted Suhu (°C)', fontsize=10)
ax.set_title(f'MLR - Suhu Prediction\nR² = {r2_score(y_mlr_suhu, y_pred_all_mlr_s):.4f}', 
             fontsize=11, fontweight='bold')
ax.legend()
ax.grid(True, alpha=0.3)

# Suhu - Residual Plot
ax = axes[1, 0]
residuals_mlr_s = y_mlr_suhu - y_pred_all_mlr_s
ax.scatter(y_pred_all_mlr_s, residuals_mlr_s, color='green', alpha=0.6, s=50)
ax.axhline(y=0, color='red', linestyle='--', linewidth=2)
ax.set_xlabel('Predicted Suhu (°C)', fontsize=10)
ax.set_ylabel('Residuals', fontsize=10)
ax.set_title('Residual Plot - MLR Suhu', fontsize=11, fontweight='bold')
ax.grid(True, alpha=0.3)

# Salinitas - Actual vs Predicted
ax = axes[0, 1]
ax.scatter(y_mlr_sal, y_pred_all_mlr_sal, color='orange', alpha=0.6, s=50)
ax.plot([y_mlr_sal.min(), y_mlr_sal.max()], [y_mlr_sal.min(), y_mlr_sal.max()], 
        'r--', linewidth=2, label='Perfect Prediction')
ax.set_xlabel('Actual Salinitas (ppm)', fontsize=10)
ax.set_ylabel('Predicted Salinitas (ppm)', fontsize=10)
ax.set_title(f'MLR - Salinitas Prediction\nR² = {r2_score(y_mlr_sal, y_pred_all_mlr_sal):.4f}', 
             fontsize=11, fontweight='bold')
ax.legend()
ax.grid(True, alpha=0.3)

# Salinitas - Residual Plot
ax = axes[1, 1]
residuals_mlr_sal = y_mlr_sal - y_pred_all_mlr_sal
ax.scatter(y_pred_all_mlr_sal, residuals_mlr_sal, color='purple', alpha=0.6, s=50)
ax.axhline(y=0, color='red', linestyle='--', linewidth=2)
ax.set_xlabel('Predicted Salinitas (ppm)', fontsize=10)
ax.set_ylabel('Residuals', fontsize=10)
ax.set_title('Residual Plot - MLR Salinitas', fontsize=11, fontweight='bold')
ax.grid(True, alpha=0.3)

# pH - Actual vs Predicted
ax = axes[0, 2]
ax.scatter(y_mlr_ph, y_pred_all_mlr_ph, color='cyan', alpha=0.8, s=80, edgecolors='black', linewidth=1.5)
ax.plot([y_mlr_ph.min(), y_mlr_ph.max()], [y_mlr_ph.min(), y_mlr_ph.max()], 
        'r--', linewidth=2, label='Perfect Prediction')
ax.set_xlabel('Actual pH', fontsize=10)
ax.set_ylabel('Predicted pH', fontsize=10)
ax.set_title(f'MLR - pH Prediction\nR² = {r2_score(y_mlr_ph, y_pred_all_mlr_ph):.4f}', 
             fontsize=11, fontweight='bold')
ax.legend()
ax.grid(True, alpha=0.3)

# pH - Residual Plot
ax = axes[1, 2]
residuals_mlr_ph = y_mlr_ph - y_pred_all_mlr_ph
ax.scatter(y_pred_all_mlr_ph, residuals_mlr_ph, color='magenta', alpha=0.8, s=80, edgecolors='black', linewidth=1.5)
ax.axhline(y=0, color='red', linestyle='--', linewidth=2)
ax.set_xlabel('Predicted pH', fontsize=10)
ax.set_ylabel('Residuals', fontsize=10)
ax.set_title('Residual Plot - MLR pH', fontsize=11, fontweight='bold')
ax.grid(True, alpha=0.3)

plt.tight_layout()
plt.savefig('/home/user/multi_linear_regression_analysis.png', dpi=300, bbox_inches='tight')
print("✓ Grafik Multi-Linear Regression disimpan: multi_linear_regression_analysis.png")

# Grafik 3: Comparison Bar Chart - Model Performance
fig, axes = plt.subplots(2, 2, figsize=(16, 12))
fig.suptitle('MODEL PERFORMANCE COMPARISON - Evaluation Metrics', fontsize=16, fontweight='bold')

metrics = ['MSE', 'MAE', 'R2', 'MAPE']
colors_poly = ['#FF6B6B', '#4ECDC4', '#45B7D1']
colors_mlr = ['#95E1D3', '#F38181', '#EAFFD0']

# Polynomial Regression Metrics
poly_models = ['Suhu', 'Salinitas', 'pH']
for idx, metric in enumerate(metrics):
    ax = axes[idx // 2, idx % 2]
    
    poly_values = [results_suhu_poly[metric], results_sal_poly[metric], results_ph_poly[metric]]
    
    x = np.arange(len(poly_models))
    width = 0.35
    
    bars = ax.bar(x, poly_values, width, label='Polynomial Regression', color=colors_poly, alpha=0.8, edgecolor='black')
    
    ax.set_ylabel(metric, fontsize=11, fontweight='bold')
    ax.set_title(f'{metric} - Polynomial Regression Models', fontsize=12, fontweight='bold')
    ax.set_xticks(x)
    ax.set_xticklabels(poly_models)
    ax.legend()
    ax.grid(True, alpha=0.3, axis='y')
    
    # Tambahkan nilai di atas bar
    for bar in bars:
        height = bar.get_height()
        if metric == 'MAPE':
            ax.text(bar.get_x() + bar.get_width()/2., height,
                   f'{height:.2f}%', ha='center', va='bottom', fontsize=9, fontweight='bold')
        elif metric in ['MSE', 'MAE']:
            if poly_models[bars.index(bar)] == 'Salinitas':
                ax.text(bar.get_x() + bar.get_width()/2., height,
                       f'{height:.0f}', ha='center', va='bottom', fontsize=9, fontweight='bold')
            else:
                ax.text(bar.get_x() + bar.get_width()/2., height,
                       f'{height:.4f}', ha='center', va='bottom', fontsize=9, fontweight='bold')
        else:
            ax.text(bar.get_x() + bar.get_width()/2., height,
                   f'{height:.4f}', ha='center', va='bottom', fontsize=9, fontweight='bold')

plt.tight_layout()
plt.savefig('/home/user/model_performance_comparison.png', dpi=300, bbox_inches='tight')
print("✓ Grafik Model Performance Comparison disimpan: model_performance_comparison.png")

# Grafik 4: Feature Importance - MLR Coefficients
fig, axes = plt.subplots(1, 3, figsize=(18, 6))
fig.suptitle('MULTI-LINEAR REGRESSION - Feature Coefficients', fontsize=16, fontweight='bold')

# MLR Suhu - Coefficients
ax = axes[0]
features_s = ['Salinitas', 'pH']
coef_s = mlr_suhu.coef_
bars = ax.barh(features_s, coef_s, color=['#FF6B6B', '#4ECDC4'], alpha=0.8, edgecolor='black', linewidth=1.5)
ax.set_xlabel('Coefficient Value', fontsize=11, fontweight='bold')
ax.set_title('MLR Suhu - Feature Importance', fontsize=12, fontweight='bold')
ax.grid(True, alpha=0.3, axis='x')
for i, (bar, val) in enumerate(zip(bars, coef_s)):
    ax.text(val, i, f'  {val:.6f}', va='center', fontsize=10, fontweight='bold')

# MLR Salinitas - Coefficients
ax = axes[1]
features_sal = ['Suhu', 'pH']
coef_sal = mlr_sal.coef_
bars = ax.barh(features_sal, coef_sal, color=['#45B7D1', '#F38181'], alpha=0.8, edgecolor='black', linewidth=1.5)
ax.set_xlabel('Coefficient Value', fontsize=11, fontweight='bold')
ax.set_title('MLR Salinitas - Feature Importance', fontsize=12, fontweight='bold')
ax.grid(True, alpha=0.3, axis='x')
for i, (bar, val) in enumerate(zip(bars, coef_sal)):
    ax.text(val, i, f'  {val:.2f}', va='center', fontsize=10, fontweight='bold')

# MLR pH - Coefficients
ax = axes[2]
features_ph = ['Suhu', 'Salinitas']
coef_ph = mlr_ph_model.coef_
bars = ax.barh(features_ph, coef_ph, color=['#95E1D3', '#EAFFD0'], alpha=0.8, edgecolor='black', linewidth=1.5)
ax.set_xlabel('Coefficient Value', fontsize=11, fontweight='bold')
ax.set_title('MLR pH - Feature Importance', fontsize=12, fontweight='bold')
ax.grid(True, alpha=0.3, axis='x')
for i, (bar, val) in enumerate(zip(bars, coef_ph)):
    if i == 1:  # Salinitas coefficient sangat kecil
        ax.text(val, i, f'  {val:.10f}', va='center', fontsize=10, fontweight='bold')
    else:
        ax.text(val, i, f'  {val:.6f}', va='center', fontsize=10, fontweight='bold')

plt.tight_layout()
plt.savefig('/home/user/mlr_feature_coefficients.png', dpi=300, bbox_inches='tight')
print("✓ Grafik MLR Feature Coefficients disimpan: mlr_feature_coefficients.png")

# ============================================================================
# EXPORT RESULTS TO CSV
# ============================================================================

print("\n" + "="*80)
print("Menyimpan hasil ke file CSV...")
print("="*80)

# Save polynomial regression results
df_poly_results.to_csv('/home/user/polynomial_regression_results.csv', index=False)
print("✓ Polynomial Regression Results: polynomial_regression_results.csv")

# Save multi-linear regression results
df_mlr_results.to_csv('/home/user/multi_linear_regression_results.csv', index=False)
print("✓ Multi-Linear Regression Results: multi_linear_regression_results.csv")

# Save combined dataset
df_combined.to_csv('/home/user/combined_sensor_data.csv', index=False)
print("✓ Combined Sensor Data: combined_sensor_data.csv")

# Save detailed predictions - Terpisah karena panjang berbeda
df_pred_suhu = pd.DataFrame({
    'Suhu_Aktual': y_suhu,
    'Suhu_Predicted_Poly': y_pred_suhu
})
df_pred_suhu.to_csv('/home/user/model_predictions_suhu.csv', index=False)

df_pred_salinitas = pd.DataFrame({
    'Salinitas_Aktual': y_salinitas,
    'Salinitas_Predicted_Poly': y_pred_sal
})
df_pred_salinitas.to_csv('/home/user/model_predictions_salinitas.csv', index=False)

df_pred_ph = pd.DataFrame({
    'pH_Aktual': y_ph,
    'pH_Predicted_Poly': y_pred_ph
})
df_pred_ph.to_csv('/home/user/model_predictions_ph.csv', index=False)
print("✓ Model Predictions: model_predictions_suhu.csv, model_predictions_salinitas.csv, model_predictions_ph.csv")

print("\n" + "="*80)
print("ANALISIS SELESAI!")
print("="*80)
print("\nFile yang telah dibuat:")
print("1. polynomial_regression_analysis.png - Visualisasi Polynomial Regression")
print("2. multi_linear_regression_analysis.png - Visualisasi Multi-Linear Regression")
print("3. model_performance_comparison.png - Perbandingan Performa Model")
print("4. mlr_feature_coefficients.png - Feature Importance MLR")
print("5. polynomial_regression_results.csv - Hasil Evaluasi Polynomial Regression")
print("6. multi_linear_regression_results.csv - Hasil Evaluasi Multi-Linear Regression")
print("7. combined_sensor_data.csv - Dataset Gabungan Sensor")
print("8. model_predictions_suhu.csv - Prediksi Model Suhu vs Aktual")
print("9. model_predictions_salinitas.csv - Prediksi Model Salinitas vs Aktual")
print("10. model_predictions_ph.csv - Prediksi Model pH vs Aktual")
print("\nSemua file tersedia di: /home/user/")
print("="*80)
