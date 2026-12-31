from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import joblib
import numpy as np
import pandas as pd
import requests

BASE_DIR = Path(__file__).resolve().parent
CROP_MODEL_PATH = BASE_DIR / "models" / "crop_model.pkl"
FERT_MODEL_PATH = BASE_DIR / "models" / "fertilizer_model.pkl"
CROP_DATASET_PATH = BASE_DIR / "datasets" / "crop_data.csv"

CROP_FEATURE_COLS = ["N", "P", "K", "temperature", "humidity", "ph", "rainfall"]
FERT_NUM_COLS = ["N", "P", "K", "soil_ph", "rainfall"]
SUPPORTED_CROPS = ["Wheat", "Rice", "Maize", "Barley", "Soybean"]
DEFAULT_CROP_PROB_THRESHOLD = 10.0  # Minimum probability (%) to display as suitable


def get_supported_crops() -> List[str]:
    """Return exact sorted crop class names supported by the trained Random Forest model."""
    model, le = load_crop_model()
    if model is not None and le is not None and hasattr(le, "classes_"):
        return sorted(str(c) for c in le.classes_)
    return []


def get_fertilizer_supported_crops() -> List[str]:
    """Return exact crop names supported by the trained fertilizer model encoder."""
    model, enc = load_fertilizer_model()
    if model is not None and enc is not None and hasattr(enc, "categories_"):
        return sorted(str(c) for c in enc.categories_[0])
    return SUPPORTED_CROPS


def get_available_crops_count() -> int:
    """Return exact number of crops supported by the trained crop model (fallback to dataset)."""
    supported = get_supported_crops()
    if supported:
        return len(supported)
    if CROP_DATASET_PATH.exists():
        try:
            df = pd.read_csv(CROP_DATASET_PATH)
            target_col = "crop" if "crop" in df.columns else ("label" if "label" in df.columns else None)
            if target_col:
                return int(df[target_col].nunique())
        except Exception:
            pass
    return 0


def load_crop_model() -> Tuple[Optional[Any], Optional[Any]]:
    if not CROP_MODEL_PATH.exists():
        return None, None
    data = joblib.load(CROP_MODEL_PATH)
    return data.get("model"), data.get("label_encoder")


def load_fertilizer_model() -> Tuple[Optional[Any], Optional[Any]]:
    if not FERT_MODEL_PATH.exists():
        return None, None
    data = joblib.load(FERT_MODEL_PATH)
    return data.get("model"), data.get("encoder")


def predict_crop(
    nitrogen: float,
    phosphorus: float,
    potassium: float,
    temperature: float,
    humidity: float,
    ph: float,
    rainfall: float,
    min_prob_pct: float = DEFAULT_CROP_PROB_THRESHOLD,
) -> Optional[Dict[str, Any]]:
    """Run Random Forest crop prediction and return best + all suitable crops >= threshold."""
    model, le = load_crop_model()
    if model is None or le is None:
        return None

    df = pd.DataFrame(
        [[nitrogen, phosphorus, potassium, temperature, humidity, ph, rainfall]],
        columns=CROP_FEATURE_COLS,
    )

    probabilities: Dict[str, float] = {}
    if hasattr(model, "predict_proba"):
        probs = model.predict_proba(df)[0]
        class_labels = le.inverse_transform(model.classes_) if hasattr(model, "classes_") else le.classes_
        for idx, cls_name in enumerate(class_labels):
            probabilities[str(cls_name)] = float(probs[idx] * 100.0)
        sorted_pairs = sorted(probabilities.items(), key=lambda x: x[1], reverse=True)
    else:
        pred_idx = model.predict(df)
        crop_name = str(le.inverse_transform(pred_idx)[0])
        probabilities[crop_name] = 100.0
        sorted_pairs = [(crop_name, 100.0)]

    best_crop, best_prob = sorted_pairs[0]
    suitable_pairs = [(c, p) for c, p in sorted_pairs if p > 0.0 and p >= min_prob_pct]
    if not suitable_pairs:
        suitable_pairs = [(best_crop, best_prob)]

    other_suitable = [
        {"crop": c, "probability": p}
        for c, p in suitable_pairs
        if c != best_crop
    ]

    return {
        "crop": best_crop,
        "confidence": best_prob,
        "probabilities": probabilities,
        "suitable_crops": [{"crop": c, "probability": p} for c, p in suitable_pairs],
        "other_suitable_crops": other_suitable,
        "threshold_pct": min_prob_pct,
    }


def predict_fertilizer(
    nitrogen: float,
    phosphorus: float,
    potassium: float,
    soil_ph: float,
    rainfall: float,
    crop: str,
) -> Optional[Dict[str, Any]]:
    """Run real Random Forest Regressor fertilizer prediction."""
    model, enc = load_fertilizer_model()
    if model is None or enc is None:
        return None

    crop_df = pd.DataFrame([[crop]], columns=["crop"])
    crop_encoded = enc.transform(crop_df)
    crop_cols = list(enc.get_feature_names_out(["crop"]))

    num_df = pd.DataFrame(
        [[nitrogen, phosphorus, potassium, soil_ph, rainfall]],
        columns=FERT_NUM_COLS,
    )
    enc_df = pd.DataFrame(crop_encoded, columns=crop_cols)
    features_df = pd.concat([num_df, enc_df], axis=1)

    amount = float(model.predict(features_df)[0])

    # Nutrient level classification keys for advisory notes
    def _level(val: float) -> str:
        if val < 50:
            return "low"
        if val > 140:
            return "high"
        return "optimal"

    return {
        "amount_kg_ha": round(amount, 1),
        "n_level": _level(nitrogen),
        "p_level": _level(phosphorus),
        "k_level": _level(potassium),
        "ph_status": "acidic" if soil_ph < 5.5 else ("alkaline" if soil_ph > 7.5 else "balanced"),
    }


def fetch_live_weather(city_name: str) -> Dict[str, Any]:
    """Geocode city and fetch current + hourly weather from Open-Meteo API."""
    clean_city = city_name.strip()
    if not clean_city:
        return {"ok": False, "error_key": "weather_err_empty_city"}

    geo_url = "https://geocoding-api.open-meteo.com/v1/search"
    try:
        geo_resp = requests.get(
            geo_url,
            params={"name": clean_city, "count": 1, "language": "en", "format": "json"},
            timeout=8,
        )
        geo_resp.raise_for_status()
        geo_data = geo_resp.json()
        results = geo_data.get("results")
        if not results:
            return {"ok": False, "error_key": "weather_err_not_found"}

        loc = results[0]
        lat, lon = loc["latitude"], loc["longitude"]
        resolved_name = loc.get("name", clean_city)
        country = loc.get("country", "")
        region = loc.get("admin1", "")

        forecast_url = "https://api.open-meteo.com/v1/forecast"
        w_resp = requests.get(
            forecast_url,
            params={
                "latitude": lat,
                "longitude": lon,
                "current": "temperature_2m,relative_humidity_2m,rain,wind_speed_10m,weather_code",
                "hourly": "temperature_2m,rain",
                "forecast_days": 1,
                "timezone": "auto",
            },
            timeout=8,
        )
        w_resp.raise_for_status()
        w_data = w_resp.json()
        current = w_data.get("current", {})
        hourly = w_data.get("hourly", {})

        return {
            "ok": True,
            "city": resolved_name,
            "region": region,
            "country": country,
            "latitude": lat,
            "longitude": lon,
            "temperature": current.get("temperature_2m"),
            "humidity": current.get("relative_humidity_2m"),
            "rainfall": current.get("rain"),
            "wind_speed": current.get("wind_speed_10m"),
            "weather_code": current.get("weather_code"),
            "hourly": hourly,
        }
    except requests.RequestException:
        return {"ok": False, "error_key": "weather_err_network"}
    except Exception:
        return {"ok": False, "error_key": "weather_err_network"}


def evaluate_irrigation(
    temperature: float,
    humidity: float,
    rainfall: float,
    soil_moisture: Optional[float] = None,
) -> Dict[str, Any]:
    """Rule-based agricultural irrigation assessment returning status & recommendation keys."""
    if soil_moisture is not None and soil_moisture < 25:
        status = "urgent"
        advice_key = "irrig_urgent_soil"
        schedule_key = "irrig_sched_urgent"
    elif rainfall < 25 and temperature > 30 and humidity < 45:
        status = "urgent"
        advice_key = "irrig_urgent_hot_dry"
        schedule_key = "irrig_sched_urgent"
    elif rainfall < 50 and (soil_moisture is None or soil_moisture < 50):
        status = "moderate"
        advice_key = "irrig_moderate_low_rain"
        schedule_key = "irrig_sched_moderate"
    elif temperature > 32 and humidity < 40:
        status = "moderate"
        advice_key = "irrig_moderate_heat"
        schedule_key = "irrig_sched_moderate"
    else:
        status = "optimal"
        advice_key = "irrig_optimal_ok"
        schedule_key = "irrig_sched_optimal"

    return {
        "status": status,
        "advice_key": advice_key,
        "schedule_key": schedule_key,
    }


def calculate_yield_estimation(
    area_acres: float,
    expected_yield_per_acre: float,
    loss_percent: float = 0.0,
    selling_price_per_kg: float = 0.0,
) -> Dict[str, float]:
    """Compute gross harvest, post-harvest net production, and projected market value."""
    gross_production_kg = area_acres * expected_yield_per_acre
    loss_kg = gross_production_kg * (loss_percent / 100.0)
    net_production_kg = max(0.0, gross_production_kg - loss_kg)
    net_quintals = net_production_kg / 100.0
    net_tonnes = net_production_kg / 1000.0
    projected_value = net_production_kg * selling_price_per_kg

    return {
        "gross_production_kg": gross_production_kg,
        "loss_kg": loss_kg,
        "net_production_kg": net_production_kg,
        "net_quintals": net_quintals,
        "net_tonnes": net_tonnes,
        "projected_value": projected_value,
    }


def calculate_yield_and_cost(
    area_acres: float,
    expected_yield_per_acre: float,
    selling_price_per_kg: float,
    seed_cost_per_acre: float,
    fert_cost_per_acre: float,
    irr_cost_per_acre: float,
    labour_cost_per_acre: float,
    other_expenses: float,
) -> Dict[str, float]:
    """Compute total production, investment, expected revenue, profit, and ROI."""
    total_production = area_acres * expected_yield_per_acre
    expected_revenue = total_production * selling_price_per_kg

    seed_total = area_acres * seed_cost_per_acre
    fert_total = area_acres * fert_cost_per_acre
    irr_total = area_acres * irr_cost_per_acre
    labour_total = area_acres * labour_cost_per_acre

    total_investment = seed_total + fert_total + irr_total + labour_total + other_expenses
    estimated_profit = expected_revenue - total_investment
    roi_percent = (estimated_profit / total_investment * 100.0) if total_investment > 0 else 0.0

    return {
        "total_production": total_production,
        "total_investment": total_investment,
        "expected_revenue": expected_revenue,
        "estimated_profit": estimated_profit,
        "roi_percent": roi_percent,
        "seed_total": seed_total,
        "fert_total": fert_total,
        "irr_total": irr_total,
        "labour_total": labour_total,
        "other_expenses": other_expenses,
    }
