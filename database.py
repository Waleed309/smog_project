import sqlite3
import numpy as np
import pandas as pd
import requests
from config import AQ_URL, WX_URL

DB_NAME = "smog_database.db"


def get_connection():
    return sqlite3.connect(DB_NAME, check_same_thread=False)


def init_db():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS air_quality_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            city TEXT NOT NULL,
            area TEXT NOT NULL,
            timestamp TEXT NOT NULL,
            pm2_5 REAL NOT NULL,
            pm10 REAL NOT NULL,
            temperature_2m REAL NOT NULL,
            relative_humidity_2m REAL NOT NULL,
            wind_speed_10m REAL NOT NULL,
            surface_pressure REAL NOT NULL,
            UNIQUE(city, area, timestamp)
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS weekly_forecasts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT NOT NULL,
            city TEXT NOT NULL,
            area TEXT NOT NULL,
            forecast_date TEXT NOT NULL,
            day_name TEXT NOT NULL,
            predicted_pm25 REAL NOT NULL,
            risk_level TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()


def _now_pk() -> pd.Timestamp:
    return pd.Timestamp.now(tz="Asia/Karachi").tz_localize(None).floor("h")


def generate_offline_seed(city: str, area: str, lat: float, lon: float) -> pd.DataFrame:
    rng = np.random.default_rng(int(abs(lat * 1000 + lon * 10)))
    t = pd.date_range(end=_now_pk(), periods=24 * 60, freq="h")
    day = np.arange(len(t)) / 24
    hr = t.hour.values
    wind = np.clip(7 + 4.5 * np.sin(day / 2.3) + rng.normal(0, 1.8, len(t)), 1, 28)
    hum = np.clip(65 + 22 * np.sin(day / 3.1 + 1) + rng.normal(0, 5, len(t)), 20, 98)
    temp = 17 + 7 * np.sin((hr - 9) / 24 * 2 * np.pi) + rng.normal(0, 1, len(t))
    pm25 = np.clip(
        115 + 65 * np.sin(day / 4.5) + 0.9 * (hum - 60) - 4.2 * wind
        + 25 * np.cos((hr - 4) / 24 * 2 * np.pi) + rng.normal(0, 10, len(t)),
        12, 420,
    )
    return pd.DataFrame({
        "timestamp": t.strftime("%Y-%m-%d %H:%M:%S"),
        "pm2_5": np.round(pm25, 1),
        "pm10": np.round(pm25 * 1.55 + rng.normal(0, 8, len(t)), 1),
        "temperature_2m": np.round(temp, 1),
        "relative_humidity_2m": np.round(hum, 1),
        "wind_speed_10m": np.round(wind, 1),
        "surface_pressure": np.round(1012 + 5 * np.sin(day / 3), 1),
    })


def sync_api_to_db(city: str, area: str, lat: float, lon: float) -> str:
    init_db()
    source = "live"
    try:
        common = {
            "latitude": lat,
            "longitude": lon,
            "past_days": 60,
            "forecast_days": 1,
            "timezone": "Asia/Karachi",
        }
        aq = requests.get(AQ_URL, params={**common, "hourly": "pm10,pm2_5"}, timeout=15)
        wx = requests.get(
            WX_URL,
            params={**common, "hourly": "temperature_2m,relative_humidity_2m,wind_speed_10m,surface_pressure"},
            timeout=15,
        )
        aq.raise_for_status()
        wx.raise_for_status()
        a = pd.DataFrame(aq.json()["hourly"])
        w = pd.DataFrame(wx.json()["hourly"])
        df = a.merge(w, on="time")
        df["time"] = pd.to_datetime(df["time"])
        df = df[df["time"] <= _now_pk()].dropna().reset_index(drop=True)
        if len(df) < 200:
            raise ValueError("Insufficient API rows")
        df["timestamp"] = df["time"].dt.strftime("%Y-%m-%d %H:%M:%S")
    except Exception:
        df = generate_offline_seed(city, area, lat, lon)
        source = "offline_seed"

    conn = get_connection()
    cur = conn.cursor()
    rows = [
        (
            city,
            area,
            r["timestamp"],
            float(r["pm2_5"]),
            float(r["pm10"]),
            float(r["temperature_2m"]),
            float(r["relative_humidity_2m"]),
            float(r["wind_speed_10m"]),
            float(r["surface_pressure"]),
        )
        for _, r in df.iterrows()
    ]
    cur.executemany("""
        INSERT OR REPLACE INTO air_quality_history
        (city, area, timestamp, pm2_5, pm10, temperature_2m, relative_humidity_2m, wind_speed_10m, surface_pressure)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, rows)
    conn.commit()
    conn.close()
    return source


def load_area_history_from_db(city: str, area: str) -> pd.DataFrame:
    init_db()
    conn = get_connection()
    df = pd.read_sql_query(
        """
        SELECT id, timestamp, pm2_5, pm10, temperature_2m, relative_humidity_2m, wind_speed_10m, surface_pressure
        FROM air_quality_history
        WHERE city = ? AND area = ?
        ORDER BY timestamp ASC
        """,
        conn,
        params=(city, area),
    )
    conn.close()
    if not df.empty:
        df["time"] = pd.to_datetime(df["timestamp"])
    return df


def insert_manual_record(city: str, area: str, ts_str: str, pm25: float, pm10: float, temp: float, hum: float, wind: float, press: float):
    init_db()
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        INSERT OR REPLACE INTO air_quality_history
        (city, area, timestamp, pm2_5, pm10, temperature_2m, relative_humidity_2m, wind_speed_10m, surface_pressure)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (city, area, ts_str, pm25, pm10, temp, hum, wind, press))
    conn.commit()
    conn.close()


def save_weekly_forecast_to_db(city: str, area: str, forecast_rows: list):
    init_db()
    conn = get_connection()
    cur = conn.cursor()
    now_str = _now_pk().strftime("%Y-%m-%d %H:%M:%S")
    cur.execute("DELETE FROM weekly_forecasts WHERE city = ? AND area = ?", (city, area))
    cur.executemany("""
        INSERT INTO weekly_forecasts (created_at, city, area, forecast_date, day_name, predicted_pm25, risk_level)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, [(now_str, city, area, r["Date"], r["Day"], r["Predicted PM2.5"], r["Status"]) for r in forecast_rows])
    conn.commit()
    conn.close()


def get_db_stats() -> dict:
    init_db()
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM air_quality_history")
    hist_count = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM weekly_forecasts")
    fc_count = cur.fetchone()[0]
    conn.close()
    return {"history_rows": hist_count, "forecast_rows": fc_count}