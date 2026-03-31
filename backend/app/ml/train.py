"""
Train the forest fire risk prediction model.
Run: python -m app.ml.train  (from backend/ directory)
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.metrics import classification_report, accuracy_score

MODEL_DIR = os.path.join(os.path.dirname(__file__), "saved_model")
MODEL_PATH = os.path.join(MODEL_DIR, "rf_model.pkl")
SCALER_PATH = os.path.join(MODEL_DIR, "scaler.pkl")
ENCODERS_PATH = os.path.join(MODEL_DIR, "encoders.pkl")
DATA_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "training_data.csv")

RISK_LABEL_ORDER = ["low", "moderate", "high", "extreme", "catastrophic"]

NUMERIC_FEATURES = [
    "temperature", "humidity", "wind_speed", "rainfall_7day",
    "drought_factor", "vegetation_index", "ffdi",
]
CATEGORICAL_FEATURES = ["season", "region"]
TARGET = "fire_risk_level"


def load_and_prepare(data_path: str):
    df = pd.read_csv(data_path)

    encoders = {}
    for col in CATEGORICAL_FEATURES:
        le = LabelEncoder()
        df[col + "_enc"] = le.fit_transform(df[col])
        encoders[col] = le

    feature_cols = NUMERIC_FEATURES + [c + "_enc" for c in CATEGORICAL_FEATURES]
    X = df[feature_cols].values
    y = df[TARGET].values

    label_enc = LabelEncoder()
    label_enc.classes_ = np.array(RISK_LABEL_ORDER)
    y_enc = label_enc.transform(y)
    encoders[TARGET] = label_enc

    return X, y_enc, feature_cols, encoders


def train():
    os.makedirs(MODEL_DIR, exist_ok=True)

    if not os.path.exists(DATA_PATH):
        print("Training data not found. Generating now...")
        from app.data.generate_training_data import generate_data
        df = generate_data()
        df.to_csv(DATA_PATH, index=False)
        print(f"Generated and saved to {DATA_PATH}")

    print("Loading data...")
    X, y, feature_cols, encoders = load_and_prepare(DATA_PATH)

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)

    print("Training Random Forest classifier...")
    model = RandomForestClassifier(
        n_estimators=200,
        max_depth=20,
        min_samples_split=5,
        class_weight="balanced",
        random_state=42,
        n_jobs=-1,
    )
    model.fit(X_train_scaled, y_train)

    y_pred = model.predict(X_test_scaled)
    acc = accuracy_score(y_test, y_pred)
    print(f"\nTest Accuracy: {acc:.4f}")
    print("\nClassification Report:")
    print(classification_report(y_test, y_pred, target_names=RISK_LABEL_ORDER))

    print("\nTop Feature Importances:")
    importances = sorted(
        zip(feature_cols, model.feature_importances_),
        key=lambda x: x[1], reverse=True
    )
    for feat, imp in importances[:10]:
        print(f"  {feat}: {imp:.4f}")

    joblib.dump(model, MODEL_PATH)
    joblib.dump(scaler, SCALER_PATH)
    joblib.dump(encoders, ENCODERS_PATH)
    print(f"\nModel saved to {MODEL_PATH}")
    print(f"Scaler saved to {SCALER_PATH}")
    print(f"Encoders saved to {ENCODERS_PATH}")


if __name__ == "__main__":
    train()
