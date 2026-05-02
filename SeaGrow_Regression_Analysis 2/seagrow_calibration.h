/*
 * SeaGrow Sensor Calibration - Auto-generated
 * Generated: 2025-10-18 06:43:59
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
 * Polynomial Degree: 4
 */
float calibrate_suhu(float raw_value) {
    float x = raw_value;
    float x2 = x * x;
    float x3 = x2 * x;
    float x4 = x3 * x;
    
    return 144531371.3789865673f + 
           -19699619.1216930375f * x +
           1006883.7577186780f * x2 +
           -22872.4555334345f * x3 +
           194.8372588860f * x4;
}

/**
 * Calibrate salinity sensor
 * Polynomial Degree: 4
 */
float calibrate_salinitas(float raw_value) {
    float x = raw_value;
    float x2 = x * x;
    float x3 = x2 * x;
    float x4 = x3 * x;
    
    float result = -774.8789068644f + 
                   2.8918264114f * x +
                   -5.392567784879052e-05f * x2 +
                   -8.112201003790302e-09f * x3 +
                   3.062326399882968e-13f * x4;
    
    return max(0.0f, result);  // Clamp to positive
}

/**
 * Calibrate pH sensor (PH4502C)
 * Polynomial Degree: 2
 */
float calibrate_ph(float raw_value) {
    float x = raw_value;
    float x2 = x * x;
    
    return 3.9464077769f + 
           0.1486257114f * x +
           0.0440818567f * x2;
}

/**
 * Cross-validate pH using MLR model
 * Returns predicted pH based on temperature and salinity
 */
float mlr_validate_ph(float suhu_calibrated, float salinitas_calibrated) {
    // Standardization
    float suhu_scaled = (suhu_calibrated - 29.3733333333f) / 0.2249938271f;
    float sal_scaled = (salinitas_calibrated - 6680.0333333333f) / 5598.0587973769f;
    
    // MLR prediction
    return 7.8221429743f + 
           -0.2507115901f * suhu_scaled +
           1.2258271997f * sal_scaled;
}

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
bool validate_sensors(float suhu, float salinitas, float ph, float ph_mlr) {
    bool suhu_valid = (suhu >= SUHU_MIN && suhu <= SUHU_MAX);
    bool sal_valid = (salinitas >= SALINITAS_MIN && salinitas <= SALINITAS_MAX);
    bool ph_valid = (ph >= PH_MIN && ph <= PH_MAX);
    bool mlr_valid = (abs(ph - ph_mlr) <= PH_MLR_DEVIATION_THRESHOLD);
    
    return suhu_valid && sal_valid && ph_valid && mlr_valid;
}

#endif // SEAGROW_CALIBRATION_H
