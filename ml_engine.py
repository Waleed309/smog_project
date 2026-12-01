import math
import numpy as np
import pandas as pd
import streamlit as st
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.metrics import accuracy_score, mean_absolute_error

from config import (
    CITIES,
    DAILY_FEATURES,
    DAYS_AHEAD,
    LEVELS,
    MULTAN_CITY_TO,
    MULTAN_OUTSKIRTS_FROM,
    NAMED_MULTAN_ROUTES,
    pm_to_level,
)
from database import (
    load_area_history_from_db,
    save_weekly_forecast_to_db,
    sync_api_to_db,
)


def prepare_daily_features(hourly_df: pd.DataFrame) -> pd.DataFrame:
    df = hourly_df.copy()
    df["date"] = df["time"].dt.floor("D")
    daily = (
        df.groupby("date", as_index=False)
        .agg({
            "pm2_5": "mean",
            "pm10": "mean",
            "temperature_2m": "mean",
            "relative_humidity_2m": "mean",
            "wind_speed_10m": "mean",
            "surface_pressure": "mean",
        })
        .sort_values("date")
        .reset_index(drop=True)
    )
    daily["day_of_week"] = daily["date"].dt.dayofweek
    daily["pm25_lag1"] = daily["pm2_5"].shift(1).bfill()
    daily["pm25_lag2"] = daily["pm2_5"].shift(2).bfill()
    daily["pm25_roll3"] = daily["pm2_5"].rolling(3, min_periods=1).mean()
    return daily


@st.cache_resource(ttl=1800, show_spinner=False)
def train_weekly_models(city: str, area: str, db_version: int = 0):
    lat, lon = CITIES[city][area]
    hourly_df = load_area_history_from_db(city, area)

    source = "database"
    if len(hourly_df) < 200:
        source = sync_api_to_db(city, area, lat, lon)
        hourly_df = load_area_history_from_db(city, area)

    daily = prepare_daily_features(hourly_df)
    latest_row = daily.iloc[[-1]][DAILY_FEATURES]

    targets = [f"y_day{d}" for d in DAYS_AHEAD]
    for d in DAYS_AHEAD:
        daily[f"y_day{d}"] = daily["pm2_5"].shift(-d)

    train_df = daily.dropna(subset=targets)
    X = train_df[DAILY_FEATURES]
    Y = train_df[targets]

    cut = max(1, int(len(train_df) * 0.8))
    rf_params = dict(n_estimators=150, min_samples_leaf=2, random_state=42, n_jobs=-1)

    reg_eval = RandomForestRegressor(**rf_params).fit(X[:cut], Y[:cut])
    mae_day1 = mean_absolute_error(Y.iloc[cut:, 0], reg_eval.predict(X[cut:])[:, 0])
    mae_week = mean_absolute_error(Y.iloc[cut:], reg_eval.predict(X[cut:]))

    reg_full = RandomForestRegressor(**rf_params).fit(X, Y)

    clfs = {}
    accs = []
    for d in DAYS_AHEAD:
        y_cls = Y[f"y_day{d}"].apply(pm_to_level)
        if len(y_cls[:cut].unique()) > 1:
            clf_eval = RandomForestClassifier(**rf_params).fit(X[:cut], y_cls[:cut])
            accs.append(accuracy_score(y_cls[cut:], clf_eval.predict(X[cut:])))
        else:
            accs.append(1.0)
        clfs[d] = RandomForestClassifier(**rf_params).fit(X, y_cls)

    metrics = {
        "hourly_rows": len(hourly_df),
        "daily_rows": len(train_df),
        "mae_day1": mae_day1,
        "mae_week": mae_week,
        "avg_acc": float(np.mean(accs)),
        "source": source,
    }
    return {
        "hourly_df": hourly_df,
        "daily_df": daily,
        "latest": latest_row,
        "reg": reg_full,
        "clfs": clfs,
        "metrics": metrics,
    }


def get_area_weekly_forecast(city: str, area: str, db_version: int = 0) -> dict:
    lat, lon = CITIES[city][area]
    bundle = train_weekly_models(city, area, db_version)
    x = bundle["latest"]

    pred_pm_array = bundle["reg"].predict(x)[0]
    last_hourly = bundle["hourly_df"].iloc[-1]
    last_date = bundle["daily_df"]["date"].iloc[-1]

    current_pm = float(last_hourly["pm2_5"])
    current_lvl = pm_to_level(current_pm)

    weekly_plan = []
    day_pm_map = {0: current_pm}
    day_lvl_map = {0: current_lvl}

    for idx, d in enumerate(DAYS_AHEAD):
        f_date = last_date + pd.Timedelta(days=d)
        pm_val = float(pred_pm_array[idx])
        clf = bundle["clfs"][d]
        proba = clf.predict_proba(x)[0]
        best_i = int(np.argmax(proba))
        lvl = int(clf.classes_[best_i])
        conf = float(proba[best_i])

        day_pm_map[d] = pm_val
        day_lvl_map[d] = lvl

        weekly_plan.append({
            "Day Offset": f"Day +{d}",
            "Day": f_date.strftime("%A"),
            "Date": f_date.strftime("%d %b %Y"),
            "Predicted PM2.5": round(pm_val, 1),
            "Level": lvl,
            "Status": f"{LEVELS[lvl]['emoji']} {LEVELS[lvl]['name']}",
            "Confidence": f"{conf * 100:.0f}%",
        })

    save_weekly_forecast_to_db(city, area, weekly_plan)

    return {
        "city": city,
        "area": area,
        "lat": lat,
        "lon": lon,
        "bundle": bundle,
        "last": last_hourly,
        "current_pm": current_pm,
        "current_lvl": current_lvl,
        "day_pm": day_pm_map,
        "day_lvl": day_lvl_map,
        "weekly_plan": weekly_plan,
    }


def _generate_corridors(origin: str, destination: str) -> list:
    """Builds 3 distinct road corridors (Inner City, Cantt Link, Outer Bypass) for ANY From -> To pair."""
    if (origin, destination) in NAMED_MULTAN_ROUTES:
        return NAMED_MULTAN_ROUTES[(origin, destination)]

    lat1, lon1, outskirts_factor = MULTAN_OUTSKIRTS_FROM[origin]
    lat2, lon2 = MULTAN_CITY_TO[destination]
    base_km = max(8.5, round(math.hypot(lat2 - lat1, lon2 - lon1) * 111 * 1.28, 1))

    return [
        {
            "route_name": f"Route 1 (Inner City Corridor): {origin.split(' (')[0]} → Chungi No. 9 → Gulgasht → {destination.split(' (')[0]}",
            "road_type": "Urban Arterial Road (Lower Open-Field Fog)",
            "distance_km": base_km,
            "est_time": f"{int(base_km * 1.7)} mins",
            "fog_multiplier": round(0.96 * (outskirts_factor ** 0.35), 2),
            "waypoints": [
                (origin.split(" (")[0], lat1, lon1),
                ("Chungi No. 9", 30.2140, 71.4680),
                ("Bosan / Gulgasht Rd", 30.2290, 71.4760),
                (destination.split(" (")[0], lat2, lon2),
            ],
        },
        {
            "route_name": f"Route 2 (Cantt & Central Link): {origin.split(' (')[0]} → Multan Cantt → Vehari Chowk → {destination.split(' (')[0]}",
            "road_type": "Mixed Cantt & Central Avenue",
            "distance_km": round(base_km + 2.6, 1),
            "est_time": f"{int((base_km + 2.6) * 1.6)} mins",
            "fog_multiplier": round(1.10 * (outskirts_factor ** 0.45), 2),
            "waypoints": [
                (origin.split(" (")[0], lat1, lon1),
                ("Multan Cantt", 30.1790, 71.4380),
                ("Vehari Chowk", 30.1740, 71.5120),
                (destination.split(" (")[0], lat2, lon2),
            ],
        },
        {
            "route_name": f"Route 3 (Outer Highway Bypass): {origin.split(' (')[0]} → Sher Shah / Southern Bypass → {destination.split(' (')[0]}",
            "road_type": "Open Agricultural Bypass (High Smog & Dense Fog)",
            "distance_km": round(base_km + 5.2, 1),
            "est_time": f"{int((base_km + 5.2) * 1.4)} mins",
            "fog_multiplier": round(1.32 * (outskirts_factor ** 0.55), 2),
            "waypoints": [
                (origin.split(" (")[0], lat1, lon1),
                ("Sher Shah Bypass", 30.1350, 71.3850),
                ("Bahawalpur Bypass", 30.1320, 71.4680),
                (destination.split(" (")[0], lat2, lon2),
            ],
        },
    ]


def evaluate_multan_routes(origin: str, destination: str, day_offset: int, summaries: list) -> list:
    """Evaluates all possible main routes between From and To for Smog (PM2.5), Fog Density, and Visibility."""
    routes = _generate_corridors(origin, destination)

    base_pm = float(np.mean([s["day_pm"][day_offset] for s in summaries])) if summaries else 145.0
    avg_hum = float(np.mean([s["last"]["relative_humidity_2m"] for s in summaries])) if summaries else 75.0
    avg_wind = float(np.mean([s["last"]["wind_speed_10m"] for s in summaries])) if summaries else 6.0

    evaluated = []
    for r in routes:
        mult = r["fog_multiplier"]
        wp_details = []
        wp_pms = []

        for wp_i, (wp_name, wp_lat, wp_lon) in enumerate(r["waypoints"]):
            # Outskirts highway points (start of route) have higher smog/fog than inner city points
            edge_boost = 1.15 if wp_i == 0 else (1.06 if wp_i == 1 else 0.94)
            wp_pm = round(base_pm * mult * edge_boost, 1)
            wp_pms.append(wp_pm)
            wp_lvl = pm_to_level(wp_pm)
            wp_details.append({
                "Checkpoint": wp_name,
                "lat": wp_lat,
                "lon": wp_lon,
                "PM2.5": wp_pm,
                "Level": wp_lvl,
                "Status": f"{LEVELS[wp_lvl]['emoji']} {LEVELS[wp_lvl]['name']}",
            })

        avg_route_pm = round(float(np.mean(wp_pms)), 1)
        max_route_pm = round(float(np.max(wp_pms)), 1)
        route_lvl = pm_to_level(avg_route_pm)

        fog_score = (avg_route_pm * 0.45) + (avg_hum * mult * 0.58) - (avg_wind * 2.0)
        if fog_score > 135:
            fog_status = "Dense Fog + Heavy Smog 🌫️"
            visibility_m = max(80, int(420 - fog_score * 1.5))
        elif fog_score > 90:
            fog_status = "Moderate Mist / Haze 🌥️"
            visibility_m = max(350, int(1050 - fog_score * 4.0))
        else:
            fog_status = "Clear Visibility ☀️"
            visibility_m = 2500

        safety_score = max(8, min(98, int(100 - (avg_route_pm / 3.4) - (16 if mult > 1.2 else 0))))

        evaluated.append({
            "route_name": r["route_name"],
            "road_type": r["road_type"],
            "distance_km": r["distance_km"],
            "est_time": r["est_time"],
            "avg_pm25": avg_route_pm,
            "peak_pm25": max_route_pm,
            "level": route_lvl,
            "status_badge": f"{LEVELS[route_lvl]['emoji']} {LEVELS[route_lvl]['name']}",
            "fog_status": fog_status,
            "visibility_m": visibility_m,
            "safety_score": safety_score,
            "waypoints": wp_details,
            "is_best": False,
        })

    evaluated.sort(key=lambda x: x["avg_pm25"])
    if evaluated:
        evaluated[0]["is_best"] = True

    return evaluated