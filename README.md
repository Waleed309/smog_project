🔗 **Live Interactive App:** [Launch Smart City Smog & Safe Route System](https://smogproject-6cxzt8g4rny9vbke6dcyxd.streamlit.app/)
# 🌫️ Smart City Smog Early Warning & Safe Route System

An AI-powered environmental intelligence and commuter route planning web application built with **Python, Streamlit, SQLite, Scikit-Learn, and Folium**. It monitors real-time air quality, forecasts **7-day day-wise PM2.5 smog levels**, and recommends the safest, lowest-smog/fog travel routes from Multan's outskirts (e.g., Muzaffargarh, Sher Shah, Bahawalpur Bypass) into city hubs like **NFC-IET Multan**.

---

## ✨ Key Features

- **🛣️ From → To Safe Route & Fog Advisor:** Compares multiple commuter corridors (Inner City Arterial, Central Cantt Link, and Outer Highway Bypass) for PM2.5 exposure, fog density, road visibility, and overall safety score on an interactive map.
- **📅 7-Day Multi-Step AI Forecasting:** Uses a multi-output **Random Forest Regressor** and **7 Random Forest Classifiers** to predict daily PM2.5 concentrations and risk levels (Safe, Moderate, Hazardous) from Day +1 to Day +7.
- **🗄️ SQLite Relational Storage (`smog_database.db`):** Automatically syncs live air quality and meteorological data from the Open-Meteo API into a local SQLite database and supports manual sensor entries with instant model retraining.
- **🗺️ Interactive City & Outskirts Maps:** Visualizes smog risk zones across Multan, Lahore, Faisalabad, Islamabad, and Karachi.
- **🩺 Actionable Health & Driving Advisories:** Generates tailored safety precautions based on real-time and forecasted air toxicity levels.

---

## 🏗️ Project Architecture

| File | Responsibility |
| :--- | :--- |
| `app.py` | Multi-page Streamlit application, navigation, and user interface layout |
| `config.py` | City coordinates, Multan outskirts nodes, route corridors, and AQI thresholds |
| `database.py` | SQLite schema initialization, Open-Meteo API ingestion, and manual CRUD operations |
| `ml_engine.py` | Daily feature/lag engineering, Random Forest training, and route smog/fog scoring |
| `ui_components.py` | Custom Plotly gauges, 7-day forecast strips, and Folium route/area maps |
| `styles.css` | Dark-slate glassmorphic UI styling |
| `requirements.txt` | Python package dependencies |

---

## 🚀 How to Run Locally

1. **Clone the repository:**
   ```bash
   git clone [https://github.com/Waleed309/smog_project.git](https://github.com/Waleed309/smog_project.git)
   cd smog_project
