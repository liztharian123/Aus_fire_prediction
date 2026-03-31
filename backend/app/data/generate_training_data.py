"""
Generate synthetic but climatologically realistic training data for Australian fire risk prediction.
Run: python -m app.data.generate_training_data  (from backend/ directory)
"""
import sys
import os
import math

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

import numpy as np
import pandas as pd
from app.ml.ffdi import calculate_ffdi, ffdi_to_risk_level

RANDOM_SEED = 42
N_SAMPLES = 60000

# Target class proportions (approximate realistic distribution for a fire-risk dataset)
CLASS_PROPORTIONS = {
    "low":          0.40,
    "moderate":     0.25,
    "high":         0.18,
    "extreme":      0.12,
    "catastrophic": 0.05,
}

# FFDI ranges per class
FFDI_RANGES = {
    "low":          (0.5,  11.9),
    "moderate":     (12.0, 24.9),
    "high":         (25.0, 49.9),
    "extreme":      (50.0, 99.9),
    "catastrophic": (100.0, 160.0),
}

REGIONS = ["NSW", "VIC", "QLD", "WA", "SA", "TAS", "NT", "ACT"]
SEASONS = ["summer", "autumn", "winter", "spring"]

# Region climate biases for realism
REGION_TEMP_BIAS = {"NSW": 2, "VIC": -1, "QLD": 4, "WA": 3, "SA": 3, "TAS": -5, "NT": 6, "ACT": 0}
SEASON_MAP = {12: "summer", 1: "summer", 2: "summer", 3: "autumn", 4: "autumn", 5: "autumn",
              6: "winter", 7: "winter", 8: "winter", 9: "spring", 10: "spring", 11: "spring"}


def sample_conditions_for_ffdi(target_ffdi: float, rng: np.random.Generator) -> dict:
    """
    Given a target FFDI, back-solve to plausible weather conditions.
    FFDI = 2 * exp(-0.45 + 0.987*ln(DF) - 0.0345*H + 0.0338*T + 0.0234*V)
    ln(FFDI/2) = -0.45 + 0.987*ln(DF) - 0.0345*H + 0.0338*T + 0.0234*V
    """
    target_log = math.log(max(target_ffdi / 2.0, 0.001))

    # Sample drought factor first — higher FFDI → higher DF
    if target_ffdi < 12:
        df = float(rng.uniform(0.5, 4.0))
    elif target_ffdi < 25:
        df = float(rng.uniform(2.0, 6.0))
    elif target_ffdi < 50:
        df = float(rng.uniform(4.0, 8.0))
    elif target_ffdi < 100:
        df = float(rng.uniform(6.0, 9.5))
    else:
        df = float(rng.uniform(8.0, 10.0))
    df = float(np.clip(df, 0.1, 10.0))

    # Determine remaining budget for T, H, V
    log_budget = target_log + 0.45 - 0.987 * math.log(df)

    # Sample temperature (affects fire risk strongly)
    if target_ffdi < 12:
        temp = float(rng.uniform(5, 25))
    elif target_ffdi < 50:
        temp = float(rng.uniform(20, 38))
    else:
        temp = float(rng.uniform(32, 52))
    temp = float(np.clip(temp, 5.0, 54.0))

    # Sample wind speed
    if target_ffdi < 12:
        wind = float(rng.uniform(0, 20))
    elif target_ffdi < 50:
        wind = float(rng.uniform(15, 60))
    else:
        wind = float(rng.uniform(40, 120))
    wind = float(np.clip(wind, 0.0, 120.0))

    # Solve for humidity from the FFDI equation
    # -0.0345*H = log_budget - 0.0338*T - 0.0234*V
    remaining = log_budget - 0.0338 * temp - 0.0234 * wind
    # H = -remaining / 0.0345
    hum = -remaining / 0.0345
    hum = float(np.clip(hum + float(rng.normal(0, 5)), 5.0, 98.0))

    return {"temperature": temp, "humidity": hum, "wind_speed": wind, "drought_factor": df}


def generate_data(n_samples: int = N_SAMPLES, seed: int = RANDOM_SEED) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    records = []

    for risk_level, proportion in CLASS_PROPORTIONS.items():
        n = int(n_samples * proportion)
        ffdi_min, ffdi_max = FFDI_RANGES[risk_level]

        for _ in range(n):
            target_ffdi = float(rng.uniform(ffdi_min, ffdi_max))
            conds = sample_conditions_for_ffdi(target_ffdi, rng)

            region = str(rng.choice(REGIONS))
            season = str(rng.choice(SEASONS))
            month = int(rng.integers(1, 13))

            # Add regional temperature bias
            temp = conds["temperature"] + REGION_TEMP_BIAS.get(region, 0) * 0.5
            temp = float(np.clip(temp + float(rng.normal(0, 1.5)), 5.0, 54.0))

            rainfall_7day = float(np.clip(
                (10 - conds["drought_factor"]) * 3 + float(rng.exponential(4)),
                0.0, 250.0
            ))
            vegetation_index = float(np.clip(
                0.4 + 0.15 * (rainfall_7day / 50) - 0.1 * (conds["drought_factor"] / 10) + float(rng.normal(0, 0.06)),
                0.05, 1.0
            ))

            # Recompute actual FFDI with final values
            actual_ffdi = calculate_ffdi(temp, conds["humidity"], conds["wind_speed"], conds["drought_factor"])
            actual_risk = ffdi_to_risk_level(actual_ffdi)

            records.append({
                "temperature":      round(temp, 1),
                "humidity":         round(float(np.clip(conds["humidity"], 5, 98)), 1),
                "wind_speed":       round(conds["wind_speed"], 1),
                "rainfall_7day":    round(rainfall_7day, 1),
                "drought_factor":   round(conds["drought_factor"], 2),
                "vegetation_index": round(vegetation_index, 3),
                "season":           season,
                "region":           region,
                "ffdi":             actual_ffdi,
                "fire_risk_level":  actual_risk,
            })

    df = pd.DataFrame(records).sample(frac=1, random_state=seed).reset_index(drop=True)
    return df


if __name__ == "__main__":
    output_path = os.path.join(os.path.dirname(__file__), "training_data.csv")
    print(f"Generating {N_SAMPLES} training samples...")
    df = generate_data()
    df.to_csv(output_path, index=False)
    print(f"Saved to {output_path}")
    print("\nClass distribution:")
    print(df["fire_risk_level"].value_counts())
    print("\nSample statistics:")
    print(df[["temperature", "humidity", "wind_speed", "drought_factor", "ffdi"]].describe())
