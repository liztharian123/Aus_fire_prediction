"""
Singleton ML predictor that wraps the trained Random Forest model.
"""
import os
import joblib
import numpy as np
from typing import Optional

from app.models.schemas import PredictionRequest, PredictionResponse, RegionPrediction, AustraliaPredictionResponse
from app.ml.ffdi import calculate_ffdi, ffdi_to_danger_rating

MODEL_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "ml", "saved_model")
MODEL_PATH = os.path.join(MODEL_DIR, "rf_model.pkl")
SCALER_PATH = os.path.join(MODEL_DIR, "scaler.pkl")
ENCODERS_PATH = os.path.join(MODEL_DIR, "encoders.pkl")

RISK_LABEL_ORDER = ["low", "moderate", "high", "extreme", "catastrophic"]

RECOMMENDATIONS = {
    "low": [
        "Monitor weather forecasts during dry periods.",
        "Ensure property fire safety plan is up to date.",
        "Clear dry vegetation from around buildings.",
    ],
    "moderate": [
        "Stay aware of changing conditions.",
        "Check fire ban status before lighting fires.",
        "Ensure gutters are clear of leaf litter.",
        "Have a leave-early plan prepared.",
    ],
    "high": [
        "Avoid lighting fires outdoors.",
        "Keep a water supply accessible.",
        "Monitor RFS / CFA emergency alerts.",
        "Prepare your Bushfire Survival Plan.",
        "Trim overhanging trees away from structures.",
    ],
    "extreme": [
        "Total fire ban is likely in effect - no open fires.",
        "Do not travel in or near bushland.",
        "Be prepared to leave early if in a fire-prone area.",
        "Register on emergency alert systems (VicEmergency, Fires Near Me).",
        "Have a fully-stocked emergency kit ready.",
    ],
    "catastrophic": [
        "CATASTROPHIC CONDITIONS - leave fire-risk areas now.",
        "Do not wait for warnings - self-evacuate immediately.",
        "No home is worth your life in these conditions.",
        "Contact local emergency services for evacuation assistance.",
        "Monitor ABC Emergency Radio (1300 444 833).",
    ],
}

VALID_SEASONS = {"summer", "autumn", "winter", "spring"}
VALID_REGIONS = {"NSW", "VIC", "QLD", "WA", "SA", "TAS", "NT", "ACT"}
ALL_REGIONS = list(VALID_REGIONS)


class FireRiskPredictor:
    def __init__(self):
        self._model = None
        self._scaler = None
        self._encoders = None
        self._loaded = False

    def load_model(self):
        if self._loaded:
            return
        if not os.path.exists(MODEL_PATH):
            raise RuntimeError(
                f"Model not found at {MODEL_PATH}. "
                "Run: python -m app.ml.train from the backend directory."
            )
        self._model = joblib.load(MODEL_PATH)
        self._scaler = joblib.load(SCALER_PATH)
        self._encoders = joblib.load(ENCODERS_PATH)
        self._loaded = True
        print("ML model loaded successfully.")

    def _build_feature_vector(self, req: PredictionRequest, ffdi: float) -> np.ndarray:
        season = req.season.lower()
        region = req.region.upper()

        if season not in VALID_SEASONS:
            season = "summer"
        if region not in VALID_REGIONS:
            region = "NSW"

        season_enc = self._encoders["season"].transform([season])[0]
        region_enc = self._encoders["region"].transform([region])[0]

        # Order must match train.py NUMERIC_FEATURES + CATEGORICAL_FEATURES
        features = np.array([[
            req.temperature,
            req.humidity,
            req.wind_speed,
            req.rainfall_7day,
            req.drought_factor,
            req.vegetation_index,
            ffdi,
            float(season_enc),
            float(region_enc),
        ]])
        return features

    def _predict_single(self, req: PredictionRequest) -> PredictionResponse:
        ffdi = calculate_ffdi(req.temperature, req.humidity, req.wind_speed, req.drought_factor)
        danger_rating = ffdi_to_danger_rating(ffdi)

        X = self._build_feature_vector(req, ffdi)
        X_scaled = self._scaler.transform(X)

        proba = self._model.predict_proba(X_scaled)[0]
        risk_probability = {label: round(float(p), 4) for label, p in zip(RISK_LABEL_ORDER, proba)}

        predicted_idx = int(np.argmax(proba))
        risk_level = RISK_LABEL_ORDER[predicted_idx]
        confidence = round(float(proba[predicted_idx]), 4)

        return PredictionResponse(
            risk_level=risk_level,
            risk_probability=risk_probability,
            ffdi_score=ffdi,
            danger_rating=danger_rating,
            recommendations=RECOMMENDATIONS.get(risk_level, []),
            confidence=confidence,
        )

    def _predict_australia(self, req: PredictionRequest) -> PredictionResponse:
        results = [self._predict_single(req.model_copy(update={"region": r})) for r in ALL_REGIONS]

        worst = max(results, key=lambda r: RISK_LABEL_ORDER.index(r.risk_level))
        max_ffdi = max(r.ffdi_score for r in results)
        avg_proba = {
            label: round(sum(r.risk_probability[label] for r in results) / len(results), 4)
            for label in RISK_LABEL_ORDER
        }

        return PredictionResponse(
            risk_level=worst.risk_level,
            risk_probability=avg_proba,
            ffdi_score=max_ffdi,
            danger_rating=ffdi_to_danger_rating(max_ffdi),
            recommendations=RECOMMENDATIONS.get(worst.risk_level, []),
            confidence=worst.confidence,
        )

    def predict_all_regions(self, req: PredictionRequest) -> AustraliaPredictionResponse:
        if not self._loaded:
            self.load_model()

        region_names = {
            "NSW": "New South Wales", "VIC": "Victoria", "QLD": "Queensland",
            "WA": "Western Australia", "SA": "South Australia", "TAS": "Tasmania",
            "NT": "Northern Territory", "ACT": "ACT",
        }

        region_results = []
        for rid in ALL_REGIONS:
            r = self._predict_single(req.model_copy(update={"region": rid}))
            region_results.append(RegionPrediction(
                region_id=rid,
                name=region_names[rid],
                risk_level=r.risk_level,
                ffdi_score=r.ffdi_score,
                danger_rating=r.danger_rating,
                confidence=r.confidence,
                risk_probability=r.risk_probability,
            ))

        region_results.sort(key=lambda r: RISK_LABEL_ORDER.index(r.risk_level), reverse=True)
        overall = region_results[0].risk_level
        return AustraliaPredictionResponse(overall_risk_level=overall, regions=region_results)

    def predict(self, req: PredictionRequest) -> PredictionResponse:
        if not self._loaded:
            self.load_model()

        if req.region.upper() == "AUS":
            return self._predict_australia(req)

        return self._predict_single(req)


# Module-level singleton
predictor = FireRiskPredictor()
