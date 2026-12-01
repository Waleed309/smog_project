CITIES = {
    "Multan": {
        "Nishtar Road": (30.2000, 71.4650),
        "Bosan Road": (30.2290, 71.4760),
        "Gulgasht Colony": (30.2380, 71.4960),
        "Multan Cantt": (30.1790, 71.4380),
        "NFC-IET (Khanewal Rd)": (30.2145, 71.5360),
        "Muzaffargarh City / Chenab Bridge": (30.0740, 71.1930),
        "Sher Shah Bypass": (30.1350, 71.3850),
        "Bahawalpur Bypass": (30.1320, 71.4680),
        "Vehari Chowk": (30.1740, 71.5120),
    },
    "Lahore": {
        "Gulberg": (31.5120, 74.3430),
        "Johar Town": (31.4697, 74.2728),
        "Shahdara": (31.6200, 74.2970),
        "DHA Phase 5": (31.4700, 74.4080),
    },
    "Faisalabad": {
        "Clock Tower": (31.4180, 73.0790),
        "Madina Town": (31.4300, 73.0500),
        "Samanabad": (31.4350, 73.1170),
    },
    "Islamabad": {
        "F-7": (33.7210, 73.0560),
        "G-11": (33.6680, 72.9770),
        "I-9": (33.6560, 73.0680),
    },
    "Karachi": {
        "Clifton": (24.8138, 67.0300),
        "Saddar": (24.8600, 67.0100),
        "Gulshan-e-Iqbal": (24.9200, 67.0900),
        "Korangi": (24.8300, 67.1330),
    },
}

# Multan Outskirts (From) & City Hubs (To) with Lat, Lon & Fog/Smog Exposure Factor
MULTAN_OUTSKIRTS_FROM = {
    "Muzaffargarh City (via Chenab Bridge)": (30.0740, 71.1930, 1.38),
    "Chenab Toll Plaza / MZG Road": (30.1650, 71.3350, 1.30),
    "Sher Shah Town & Bypass": (30.1350, 71.3850, 1.28),
    "Bahawalpur Road (Basti Malook / Bypass)": (30.1150, 71.4650, 1.24),
    "Shujabad Road (Nag Shah)": (30.1450, 71.4080, 1.22),
    "Khanewal Road (Qadirpur Raan)": (30.2680, 71.6350, 1.20),
    "Vehari Road (Makhdoom Rasheed)": (30.1480, 71.6150, 1.23),
    "Bosan Road North (BZU / Mattital)": (30.2650, 71.5020, 1.08),
}

MULTAN_CITY_TO = {
    "NFC-IET Multan (Khanewal Rd)": (30.2145, 71.5360),
    "Nishtar Hospital & Medical University": (30.2000, 71.4650),
    "Multan Cantt / Mall Plaza": (30.1790, 71.4380),
    "Bahauddin Zakariya University (BZU)": (30.2580, 71.4980),
    "Chungi No. 9 / Gulgasht Colony": (30.2290, 71.4760),
    "Vehari Chowk / General Bus Stand": (30.1740, 71.5120),
}

# Detailed Road-Following Waypoints for Key Outskirts -> NFC-IET / City Corridors
NAMED_MULTAN_ROUTES = {
    ("Muzaffargarh City (via Chenab Bridge)", "NFC-IET Multan (Khanewal Rd)"): [
        {
            "route_name": "Route 1 (Inner City Corridor): MZG Rd → Chungi No. 9 → Bosan Rd → NFC-IET",
            "road_type": "Urban Arterial Road (Less Open Fog)",
            "distance_km": 36.5,
            "est_time": "55 mins",
            "fog_multiplier": 1.04,
            "waypoints": [
                ("Muzaffargarh City", 30.0740, 71.1930),
                ("Chenab Bridge", 30.1650, 71.3350),
                ("Piran Ghaib (MZG Rd)", 30.1860, 71.4080),
                ("Chungi No. 9", 30.2140, 71.4680),
                ("Bosan Road", 30.2290, 71.4760),
                ("Kumharanwala Chowk", 30.2180, 71.5080),
                ("NFC-IET Multan", 30.2145, 71.5360),
            ],
        },
        {
            "route_name": "Route 2 (Southern Bypass): Chenab Bridge → Sher Shah → Bahawalpur Bypass → Vehari Chowk → NFC-IET",
            "road_type": "Open Agricultural Bypass (Heavy Smog & Dense Fog)",
            "distance_km": 41.0,
            "est_time": "50 mins",
            "fog_multiplier": 1.36,
            "waypoints": [
                ("Muzaffargarh City", 30.0740, 71.1930),
                ("Chenab Bridge", 30.1650, 71.3350),
                ("Sher Shah Bypass", 30.1350, 71.3850),
                ("Bahawalpur Bypass", 30.1320, 71.4680),
                ("Vehari Chowk", 30.1740, 71.5120),
                ("NFC-IET Multan", 30.2145, 71.5360),
            ],
        },
        {
            "route_name": "Route 3 (Cantt Central Link): MZG Rd → Pul Moj Darya → Cantt → Aziz Hotel → Vehari Chowk → NFC-IET",
            "road_type": "Mixed Cantt & Ring Road",
            "distance_km": 38.2,
            "est_time": "58 mins",
            "fog_multiplier": 1.16,
            "waypoints": [
                ("Muzaffargarh City", 30.0740, 71.1930),
                ("Chenab Bridge", 30.1650, 71.3350),
                ("Pul Moj Darya", 30.1960, 71.4480),
                ("Multan Cantt", 30.1790, 71.4380),
                ("Vehari Chowk", 30.1740, 71.5120),
                ("NFC-IET Multan", 30.2145, 71.5360),
            ],
        },
    ],
}

LEVELS = {
    0: {"name": "Safe", "color": "#10b981", "emoji": "🟢", "band": "Green"},
    1: {"name": "Moderate", "color": "#f59e0b", "emoji": "🟡", "band": "Yellow"},
    2: {"name": "Hazardous", "color": "#ef4444", "emoji": "🔴", "band": "Red"},
}

ADVICE = {
    0: [
        "No restrictions. Normal outdoor activity and highway travel are safe.",
        "Good visibility for morning commute and outdoor activities.",
        "Keep windows open for natural ventilation.",
    ],
    1: [
        "Sensitive groups (asthma, heart patients, children, elderly) should wear an N95 mask outdoors.",
        "Use low-beam fog lights while driving on outskirts highways.",
        "Limit prolonged outdoor exercise during peak morning/evening hours.",
    ],
    2: [
        "Avoid open bypass highways during dense morning/night smog & fog.",
        "Keep windows closed; use car AC on recirculation mode.",
        "Wearing an N95 mask is strictly mandatory outdoors.",
        "Use fog lights and maintain safe distance due to low visibility.",
        "Children, elderly, and respiratory patients must stay indoors.",
    ],
}

DAYS_AHEAD = [1, 2, 3, 4, 5, 6, 7]

DAILY_FEATURES = [
    "pm2_5",
    "pm10",
    "temperature_2m",
    "relative_humidity_2m",
    "wind_speed_10m",
    "surface_pressure",
    "day_of_week",
    "pm25_lag1",
    "pm25_lag2",
    "pm25_roll3",
]

AQ_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"
WX_URL = "https://api.open-meteo.com/v1/forecast"


def pm_to_level(pm: float) -> int:
    if pm <= 35.4:
        return 0
    if pm <= 150.4:
        return 1
    return 2