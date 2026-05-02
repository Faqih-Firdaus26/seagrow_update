"""
SeaGrow Model Inference - FINAL VERSION
========================================
Production-ready inference untuk kalibrasi sensor real-time

Menggunakan trained model pickle untuk akurasi maksimal

Author: Kelompok 21.15
Universitas Singaperbangsa Karawang
"""

import numpy as np
import pandas as pd
import pickle
import json
from datetime import datetime

class SeaGrowInference:
    """
    Production inference class menggunakan trained models
    """
    
    def __init__(self, model_path='trained_models.pkl'):
        """Load trained models"""
        with open(model_path, 'rb') as f:
            self.models = pickle.load(f)
        
        print("✓ Models loaded successfully!")
        print(f"  - Suhu: Polynomial Degree {self.models['suhu']['degree']}")
        print(f"  - Salinitas: Polynomial Degree {self.models['salinitas']['degree']}")
        print(f"  - pH: Polynomial Degree {self.models['ph']['degree']}")
        print(f"  - MLR pH: Cross-validation model")
    
    def calibrate_suhu(self, raw_value):
        """
        Kalibrasi sensor suhu DS18B20
        
        Input: Raw sensor reading (°C)
        Output: Calibrated temperature (°C)
        """
        X = np.array([[raw_value]])
        X_poly = self.models['suhu']['poly'].transform(X)
        calibrated = self.models['suhu']['model'].predict(X_poly)[0]
        
        return {
            'raw': round(float(raw_value), 2),
            'calibrated': round(float(calibrated), 2),
            'correction': round(float(calibrated - raw_value), 4),
            'unit': '°C'
        }
    
    def calibrate_salinitas(self, raw_value):
        """
        Kalibrasi sensor salinitas
        
        Input: Raw sensor reading (ppm)
        Output: Calibrated salinity (ppm)
        """
        X = np.array([[raw_value]])
        X_poly = self.models['salinitas']['poly'].transform(X)
        calibrated = self.models['salinitas']['model'].predict(X_poly)[0]
        
        # Clamp to positive values
        calibrated = max(0, calibrated)
        
        return {
            'raw': round(float(raw_value), 2),
            'calibrated': round(float(calibrated), 2),
            'correction': round(float(calibrated - raw_value), 2),
            'unit': 'ppm'
        }
    
    def calibrate_ph(self, raw_value, suhu_calibrated=None, salinitas_calibrated=None):
        """
        Kalibrasi sensor pH PH4502C dengan optional MLR cross-validation
        
        Input: Raw pH reading
        Output: Calibrated pH value
        """
        X = np.array([[raw_value]])
        X_poly = self.models['ph']['poly'].transform(X)
        calibrated = self.models['ph']['model'].predict(X_poly)[0]
        
        result = {
            'raw': round(float(raw_value), 2),
            'calibrated': round(float(calibrated), 2),
            'correction': round(float(calibrated - raw_value), 4),
            'unit': 'pH'
        }
        
        # MLR cross-validation jika parameter tersedia
        if suhu_calibrated is not None and salinitas_calibrated is not None:
            X_mlr = np.array([[suhu_calibrated, salinitas_calibrated]])
            X_mlr_scaled = self.models['mlr_ph']['scaler'].transform(X_mlr)
            mlr_prediction = self.models['mlr_ph']['model'].predict(X_mlr_scaled)[0]
            
            deviation = abs(calibrated - mlr_prediction)
            
            result['mlr_prediction'] = round(float(mlr_prediction), 2)
            result['mlr_deviation'] = round(float(deviation), 4)
            result['mlr_warning'] = deviation > 0.5  # Threshold 0.5 pH unit
        
        return result
    
    def process_sensor_data(self, suhu_raw, salinitas_raw, ph_raw):
        """
        Process semua sensor sekaligus dengan cross-validation
        
        Parameters:
        -----------
        suhu_raw : float
            Raw reading dari sensor suhu (°C)
        salinitas_raw : float
            Raw reading dari sensor salinitas (ppm)
        ph_raw : float
            Raw reading dari sensor pH
            
        Returns:
        --------
        dict : Complete calibration results
        """
        # Kalibrasi individual
        suhu_result = self.calibrate_suhu(suhu_raw)
        salinitas_result = self.calibrate_salinitas(salinitas_raw)
        ph_result = self.calibrate_ph(
            ph_raw,
            suhu_result['calibrated'],
            salinitas_result['calibrated']
        )
        
        # Validation status
        validation = {
            'suhu_valid': 27.0 <= suhu_result['calibrated'] <= 32.0,
            'salinitas_valid': 100 <= salinitas_result['calibrated'] <= 25000,
            'ph_valid': 3.0 <= ph_result['calibrated'] <= 11.0,
            'mlr_valid': not ph_result.get('mlr_warning', False)
        }
        
        validation['all_valid'] = all([
            validation['suhu_valid'],
            validation['salinitas_valid'],
            validation['ph_valid'],
            validation['mlr_valid']
        ])
        
        return {
            'timestamp': datetime.now().isoformat(),
            'suhu': suhu_result,
            'salinitas': salinitas_result,
            'ph': ph_result,
            'validation': validation
        }
    
    def export_for_esp32(self, output_file='seagrow_calibration.h'):
        """
        Export koefisien model ke C header file untuk ESP32
        
        Format: Arduino/ESP32 compatible header
        """
        # Extract coefficients
        suhu_model = self.models['suhu']['model']
        sal_model = self.models['salinitas']['model']
        ph_model = self.models['ph']['model']
        mlr_model = self.models['mlr_ph']['model']
        scaler = self.models['mlr_ph']['scaler']
        
        header = f"""/*
 * SeaGrow Sensor Calibration - Auto-generated
 * Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
 * 
 * Kelompok 21.15 - Universitas Singaperbangsa Karawang
 * Project: SeaGrow IoT Monitoring System
 */

#ifndef SEAGROW_CALIBRATION_H
#define SEAGROW_CALIBRATION_H

#include <Arduino.h>

// ============================================================================
// POLYNOMIAL CALIBRATION FUNCTIONS
// ============================================================================

/**
 * Calibrate temperature sensor (DS18B20)
 * Polynomial Degree: {self.models['suhu']['degree']}
 */
float calibrate_suhu(float raw_value) {{
    float x = raw_value;
    float x2 = x * x;
    float x3 = x2 * x;
    float x4 = x3 * x;
    
    return {suhu_model.intercept_:.10f}f + 
           {suhu_model.coef_[1]:.10f}f * x +
           {suhu_model.coef_[2]:.10f}f * x2 +
           {suhu_model.coef_[3]:.10f}f * x3 +
           {suhu_model.coef_[4]:.10f}f * x4;
}}

/**
 * Calibrate salinity sensor
 * Polynomial Degree: {self.models['salinitas']['degree']}
 */
float calibrate_salinitas(float raw_value) {{
    float x = raw_value;
    float x2 = x * x;
    float x3 = x2 * x;
    float x4 = x3 * x;
    
    float result = {sal_model.intercept_:.10f}f + 
                   {sal_model.coef_[1]:.10f}f * x +
                   {sal_model.coef_[2]:.15e}f * x2 +
                   {sal_model.coef_[3]:.15e}f * x3 +
                   {sal_model.coef_[4]:.15e}f * x4;
    
    return max(0.0f, result);  // Clamp to positive
}}

/**
 * Calibrate pH sensor (PH4502C)
 * Polynomial Degree: {self.models['ph']['degree']}
 */
float calibrate_ph(float raw_value) {{
    float x = raw_value;
    float x2 = x * x;
    
    return {ph_model.intercept_:.10f}f + 
           {ph_model.coef_[1]:.10f}f * x +
           {ph_model.coef_[2]:.10f}f * x2;
}}

/**
 * Cross-validate pH using MLR model
 * Returns predicted pH based on temperature and salinity
 */
float mlr_validate_ph(float suhu_calibrated, float salinitas_calibrated) {{
    // Standardization
    float suhu_scaled = (suhu_calibrated - {scaler.mean_[0]:.10f}f) / {scaler.scale_[0]:.10f}f;
    float sal_scaled = (salinitas_calibrated - {scaler.mean_[1]:.10f}f) / {scaler.scale_[1]:.10f}f;
    
    // MLR prediction
    return {mlr_model.intercept_:.10f}f + 
           {mlr_model.coef_[0]:.10f}f * suhu_scaled +
           {mlr_model.coef_[1]:.10f}f * sal_scaled;
}}

// ============================================================================
// VALIDATION THRESHOLDS
// ============================================================================

#define SUHU_MIN 27.0f
#define SUHU_MAX 32.0f

#define SALINITAS_MIN 100.0f
#define SALINITAS_MAX 25000.0f

#define PH_MIN 3.0f
#define PH_MAX 11.0f

#define PH_MLR_DEVIATION_THRESHOLD 0.5f  // Maximum acceptable deviation

/**
 * Validate all sensors
 * Returns true if all readings are within acceptable ranges
 */
bool validate_sensors(float suhu, float salinitas, float ph, float ph_mlr) {{
    bool suhu_valid = (suhu >= SUHU_MIN && suhu <= SUHU_MAX);
    bool sal_valid = (salinitas >= SALINITAS_MIN && salinitas <= SALINITAS_MAX);
    bool ph_valid = (ph >= PH_MIN && ph <= PH_MAX);
    bool mlr_valid = (abs(ph - ph_mlr) <= PH_MLR_DEVIATION_THRESHOLD);
    
    return suhu_valid && sal_valid && ph_valid && mlr_valid;
}}

#endif // SEAGROW_CALIBRATION_H
"""
        
        with open(output_file, 'w') as f:
            f.write(header)
        
        print(f"✓ ESP32 header file exported: {output_file}")
        return output_file


def demo_with_real_data():
    """
    Demo menggunakan data asli dari PDF pengujian
    """
    print("="*80)
    print("SEAGROW INFERENCE - PRODUCTION DEMO")
    print("="*80)
    print()
    
    # Load inference engine
    inference = SeaGrowInference()
    
    # Data asli dari PDF (beberapa sampel)
    test_data = pd.DataFrame({
        'No': [1, 5, 10, 15, 20, 25, 30],
        'Suhu_Sensor': [29.56, 29.50, 29.31, 29.25, 29.19, 29.25, 29.44],
        'Suhu_Aktual': [29.5, 29.5, 29.8, 29.0, 29.0, 29.3, 29.4],
        'Salinitas_Aktual': [256, 920, 3407, 5271, 6667, 11200, 21900],
        'Salinitas_Terukur': [68, 1969, 8359, 12326, 13710, 18003, 21757],
        'pH_Aktual': [4.0, 6.32, 6.89, 7.0, 7.11, 7.39, 10.0],  # Interpolated
        'pH_Terukur': [5.29, 6.49, 6.81, 7.24, 7.44, 8.21, 9.60]  # Interpolated
    })
    
    print("\nProcessing sensor data from PDF testing...")
    print("="*80)
    
    results = []
    comparison_data = []
    
    for idx, row in test_data.iterrows():
        print(f"\n📊 Sample #{row['No']}")
        print(f"{'─'*80}")
        
        # Process dengan inference engine
        result = inference.process_sensor_data(
            row['Suhu_Sensor'],
            row['Salinitas_Terukur'],
            row['pH_Terukur']
        )
        results.append(result)
        
        # Display hasil
        print(f"\n  SUHU:")
        print(f"    Sensor Reading : {result['suhu']['raw']}°C")
        print(f"    Calibrated     : {result['suhu']['calibrated']}°C")
        print(f"    Expected (PDF) : {row['Suhu_Aktual']}°C")
        print(f"    Error          : {abs(result['suhu']['calibrated'] - row['Suhu_Aktual']):.2f}°C")
        
        print(f"\n  SALINITAS:")
        print(f"    Sensor Reading : {result['salinitas']['raw']} ppm")
        print(f"    Calibrated     : {result['salinitas']['calibrated']} ppm")
        print(f"    Expected (PDF) : {row['Salinitas_Aktual']} ppm")
        print(f"    Error          : {abs(result['salinitas']['calibrated'] - row['Salinitas_Aktual']):.2f} ppm")
        
        print(f"\n  pH:")
        print(f"    Sensor Reading : {result['ph']['raw']}")
        print(f"    Calibrated     : {result['ph']['calibrated']}")
        print(f"    MLR Prediction : {result['ph'].get('mlr_prediction', 'N/A')}")
        print(f"    Expected (PDF) : {row['pH_Aktual']}")
        print(f"    Error          : {abs(result['ph']['calibrated'] - row['pH_Aktual']):.2f}")
        
        status = "✓ VALID" if result['validation']['all_valid'] else "✗ WARNING"
        print(f"\n  Validation: {status}")
        
        # Collect comparison data
        comparison_data.append({
            'Sample': row['No'],
            'Suhu_Cal': result['suhu']['calibrated'],
            'Suhu_Expected': row['Suhu_Aktual'],
            'Suhu_Error': abs(result['suhu']['calibrated'] - row['Suhu_Aktual']),
            'Sal_Cal': result['salinitas']['calibrated'],
            'Sal_Expected': row['Salinitas_Aktual'],
            'Sal_Error': abs(result['salinitas']['calibrated'] - row['Salinitas_Aktual']),
            'pH_Cal': result['ph']['calibrated'],
            'pH_Expected': row['pH_Aktual'],
            'pH_Error': abs(result['ph']['calibrated'] - row['pH_Aktual']),
            'Valid': result['validation']['all_valid']
        })
    
    # Summary statistics
    print(f"\n{'='*80}")
    print("PERFORMANCE SUMMARY")
    print(f"{'='*80}")
    
    df_comparison = pd.DataFrame(comparison_data)
    
    print(f"\nSUHU:")
    print(f"  Mean Absolute Error : {df_comparison['Suhu_Error'].mean():.4f}°C")
    print(f"  Max Error           : {df_comparison['Suhu_Error'].max():.4f}°C")
    print(f"  Min Error           : {df_comparison['Suhu_Error'].min():.4f}°C")
    
    print(f"\nSALINITAS:")
    print(f"  Mean Absolute Error : {df_comparison['Sal_Error'].mean():.2f} ppm")
    print(f"  Max Error           : {df_comparison['Sal_Error'].max():.2f} ppm")
    print(f"  Min Error           : {df_comparison['Sal_Error'].min():.2f} ppm")
    
    print(f"\npH:")
    print(f"  Mean Absolute Error : {df_comparison['pH_Error'].mean():.4f}")
    print(f"  Max Error           : {df_comparison['pH_Error'].max():.4f}")
    print(f"  Min Error           : {df_comparison['pH_Error'].min():.4f}")
    
    print(f"\nVALIDATION:")
    valid_count = df_comparison['Valid'].sum()
    total_count = len(df_comparison)
    print(f"  Valid Samples  : {valid_count}/{total_count} ({100*valid_count/total_count:.1f}%)")
    
    # Save results
    print(f"\n{'='*80}")
    print("SAVING RESULTS...")
    print(f"{'='*80}")
    
    # Save to JSON
    def convert_to_serializable(obj):
        """Convert numpy types to Python native types"""
        if isinstance(obj, (np.integer, np.floating)):
            return float(obj)
        elif isinstance(obj, np.bool_):
            return bool(obj)
        elif isinstance(obj, np.ndarray):
            return obj.tolist()
        elif isinstance(obj, dict):
            return {k: convert_to_serializable(v) for k, v in obj.items()}
        elif isinstance(obj, list):
            return [convert_to_serializable(item) for item in obj]
        return obj
    
    results_serializable = convert_to_serializable(results)
    
    with open('inference_results_final.json', 'w') as f:
        json.dump(results_serializable, f, indent=2)
    print("✓ Detailed results: inference_results_final.json")
    
    # Save comparison table
    df_comparison.to_csv('inference_comparison.csv', index=False)
    print("✓ Comparison table: inference_comparison.csv")
    
    print("\n" + df_comparison.to_string(index=False))
    
    # Export untuk ESP32
    inference.export_for_esp32('seagrow_calibration.h')
    
    return inference, results, df_comparison


if __name__ == "__main__":
    inference, results, comparison = demo_with_real_data()
    
    print("\n" + "="*80)
    print("✅ INFERENCE DEMO COMPLETED!")
    print("="*80)
    print("\nGenerated files:")
    print("  1. inference_results_final.json - Detailed inference results")
    print("  2. inference_comparison.csv - Performance comparison table")
    print("  3. seagrow_calibration.h - ESP32 Arduino header file")
    print("\n🚀 Model ready for deployment!")
