"""
services/ml_inference_service.py
ML inference service for SeaGrow sensor calibration.
"""
import os
import pickle
from datetime import datetime
from typing import Any

import numpy as np


class SeaGrowMLInferenceService:
    """Singleton-like inference service with lazy model loading."""

    def __init__(self) -> None:
        default_model_path = os.path.abspath(
            os.path.join(
                os.path.dirname(__file__),
                "..",
                "ml",
                "trained_models.pkl",
            )
        )
        self.model_path = os.getenv("ML_MODEL_PATH", default_model_path).strip()
        self._models: dict[str, Any] | None = None
        self._load_error: str | None = None
        self._load_model()

    def _load_model(self) -> None:
        if not self.model_path:
            self._load_error = "ML_MODEL_PATH is empty"
            print("[ML] Model path is empty; inference disabled.")
            return
        if not os.path.isfile(self.model_path):
            self._load_error = f"Model file not found: {self.model_path}"
            print(f"[ML] {self._load_error}; inference disabled.")
            return
        try:
            with open(self.model_path, "rb") as f:
                loaded = pickle.load(f)
            required_keys = {"suhu", "salinitas", "ph", "mlr_ph"}
            if not isinstance(loaded, dict) or not required_keys.issubset(loaded.keys()):
                self._load_error = "Model file does not contain required keys"
                print(f"[ML] {self._load_error}; inference disabled.")
                return
            self._models = loaded
            self._load_error = None
            print(f"[ML] Inference model loaded from: {self.model_path}")
        except Exception as e:
            self._load_error = str(e)
            print(f"[ML] Failed to load model: {e}")

    @property
    def is_ready(self) -> bool:
        return self._models is not None and self._load_error is None

    @property
    def load_error(self) -> str | None:
        return self._load_error

    def _to_float(self, value: Any) -> float | None:
        if value is None:
            return None
        if isinstance(value, str) and not value.strip():
            return None
        try:
            return float(value)
        except (TypeError, ValueError):
            return None

    def _calibrate_suhu(self, raw_value: float) -> dict[str, Any]:
        assert self._models is not None
        x = np.array([[raw_value]])
        x_poly = self._models["suhu"]["poly"].transform(x)
        calibrated = self._models["suhu"]["model"].predict(x_poly)[0]
        return {
            "raw": round(float(raw_value), 2),
            "calibrated": round(float(calibrated), 2),
            "correction": round(float(calibrated - raw_value), 4),
            "unit": "°C",
        }

    def _calibrate_salinity(self, raw_value: float) -> dict[str, Any]:
        assert self._models is not None
        x = np.array([[raw_value]])
        x_poly = self._models["salinitas"]["poly"].transform(x)
        calibrated = self._models["salinitas"]["model"].predict(x_poly)[0]
        calibrated = max(0.0, float(calibrated))
        return {
            "raw": round(float(raw_value), 2),
            "calibrated": round(float(calibrated), 2),
            "correction": round(float(calibrated - raw_value), 2),
            "unit": "ppm",
        }

    def _calibrate_ph(
        self, raw_value: float, suhu_calibrated: float, salinity_calibrated: float
    ) -> dict[str, Any]:
        assert self._models is not None
        x = np.array([[raw_value]])
        x_poly = self._models["ph"]["poly"].transform(x)
        calibrated = self._models["ph"]["model"].predict(x_poly)[0]

        x_mlr = np.array([[suhu_calibrated, salinity_calibrated]])
        x_mlr_scaled = self._models["mlr_ph"]["scaler"].transform(x_mlr)
        mlr_prediction = self._models["mlr_ph"]["model"].predict(x_mlr_scaled)[0]
        deviation = abs(float(calibrated) - float(mlr_prediction))

        return {
            "raw": round(float(raw_value), 2),
            "calibrated": round(float(calibrated), 2),
            "correction": round(float(calibrated - raw_value), 4),
            "unit": "pH",
            "mlr_prediction": round(float(mlr_prediction), 2),
            "mlr_deviation": round(float(deviation), 4),
            "mlr_warning": deviation > 0.5,
        }

    def calibrate_sensor_payload(self, payload: dict[str, Any]) -> dict[str, Any]:
        """
        Return payload enriched with calibration block.
        Fallbacks to raw-only mode when model/input is unavailable.
        """
        result = dict(payload or {})

        temp_raw = self._to_float(payload.get("tempC", payload.get("temperature")))
        salinity_raw = self._to_float(payload.get("salinity"))
        ph_raw = self._to_float(payload.get("pH", payload.get("ph")))

        if not self.is_ready:
            result["calibration"] = {
                "mlApplied": False,
                "reason": self._load_error or "Model unavailable",
                "raw": {"tempC": temp_raw, "salinity": salinity_raw, "pH": ph_raw},
            }
            return result

        missing = []
        if temp_raw is None:
            missing.append("tempC")
        if salinity_raw is None:
            missing.append("salinity")
        if ph_raw is None:
            missing.append("pH")
        if missing:
            result["calibration"] = {
                "mlApplied": False,
                "reason": f"Missing/invalid sensor fields: {', '.join(missing)}",
                "raw": {"tempC": temp_raw, "salinity": salinity_raw, "pH": ph_raw},
            }
            return result

        try:
            suhu_result = self._calibrate_suhu(temp_raw)
            salinity_result = self._calibrate_salinity(salinity_raw)
            ph_result = self._calibrate_ph(
                ph_raw,
                suhu_result["calibrated"],
                salinity_result["calibrated"],
            )

            validation = {
                "suhu_valid": 27.0 <= suhu_result["calibrated"] <= 32.0,
                "salinity_valid": 100 <= salinity_result["calibrated"] <= 25000,
                "ph_valid": 3.0 <= ph_result["calibrated"] <= 11.0,
                "mlr_valid": not ph_result.get("mlr_warning", False),
            }
            validation["all_valid"] = all(validation.values())

            result["calibration"] = {
                "mlApplied": True,
                "modelPath": self.model_path,
                "timestamp": datetime.now().isoformat(),
                "raw": {
                    "tempC": suhu_result["raw"],
                    "salinity": salinity_result["raw"],
                    "pH": ph_result["raw"],
                },
                "calibrated": {
                    "tempC": suhu_result["calibrated"],
                    "salinity": salinity_result["calibrated"],
                    "pH": ph_result["calibrated"],
                    "pH_MLR": ph_result["mlr_prediction"],
                },
                "correction": {
                    "tempC": suhu_result["correction"],
                    "salinity": salinity_result["correction"],
                    "pH": ph_result["correction"],
                },
                "validation": validation,
                "mlr": {
                    "prediction": ph_result["mlr_prediction"],
                    "deviation": ph_result["mlr_deviation"],
                    "warning": ph_result["mlr_warning"],
                },
            }
            return result
        except Exception as e:
            print(f"[ML] Inference failed, fallback to raw mode: {e}")
            result["calibration"] = {
                "mlApplied": False,
                "reason": f"Inference error: {e}",
                "raw": {"tempC": temp_raw, "salinity": salinity_raw, "pH": ph_raw},
            }
            return result


ml_inference_service = SeaGrowMLInferenceService()

