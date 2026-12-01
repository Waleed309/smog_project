from datetime import datetime
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from streamlit_folium import st_folium

from config import ADVICE, CITIES, LEVELS, MULTAN_CITY_TO, MULTAN_OUTSKIRTS_FROM
from database import (
    DB_NAME,
    get_db_stats,
    init_db,
    insert_manual_record,
    sync_api_to_db,
)
from ml_engine import evaluate_multan_routes, get_area_weekly_forecast
from ui_components import (
    build_map,
    build_route_map,
    gauge,
    load_css,
    render_7day_strip,
    risk_card,
    weekly_trend_chart,
)

st.set_page_config(
    page_title="Smart City Smog & Safe Route System",
    page_icon="🌫️",
    layout="wide",
    initial_sidebar_state="expanded",
)

load_css("styles.css")
init_db()

if "db_version" not in st.session_state:
    st.session_state.db_version = 0

# ----------------------------------------------------------------------------
# SIDEBAR NAVIGATION & GLOBAL FILTERS
# ----------------------------------------------------------------------------
with st.sidebar:
    st.markdown("## 🧭 Navigation Menu")
    selected_page = st.radio(
        "Choose Page",
        [
            "🛣️ From → To Route Smog Finder",
            "📊 7-Day Smog Forecast",
            "🗺️ City & Outskirts Map",
            "🗄️ Database Manager",
            "🧠 Model & Architecture",
        ],
        label_visibility="collapsed",
    )

    st.divider()
    st.markdown("### 📍 Global Settings")
    city = st.selectbox("Select City", list(CITIES.keys()))
    area = st.selectbox("Select Area", list(CITIES[city].keys()))

    day_options = {
        0: "Today (Current)",
        1: "Day +1 (Tomorrow)",
        2: "Day +2",
        3: "Day +3",
        4: "Day +4",
        5: "Day +5",
        6: "Day +6",
        7: "Day +7",
    }
    selected_day = st.selectbox(
        "Travel / Forecast Day",
        options=list(day_options.keys()),
        format_func=lambda d: day_options[d],
    )

    if st.button("🔄 Sync Live API to Database", use_container_width=True):
        with st.spinner("Syncing latest data into SQLite database..."):
            for a_name, (la, lo) in CITIES[city].items():
                sync_api_to_db(city, a_name, la, lo)
        st.cache_resource.clear()
        st.session_state.db_version += 1
        st.rerun()

    st.divider()
    stats = get_db_stats()
    st.markdown(f"**🗄️ Database:** `{DB_NAME}`")
    st.caption(f"Stored Readings: **{stats['history_rows']:,}** rows | Weekly Logs: **{stats['forecast_rows']}**")
    st.markdown(
        "**Colour Guide**  \n🟢 Safe: ≤ 35 µg/m³  \n🟡 Moderate: 36–150 µg/m³  \n🔴 Hazardous: > 150 µg/m³"
    )

# ----------------------------------------------------------------------------
# HERO HEADER & DATABASE + AI MODEL LOAD
# ----------------------------------------------------------------------------
st.markdown(
    '<div class="hero">'
    '<span class="hero-badge">● Live Environmental Intelligence &amp; Route Engine</span>'
    '<h1>🌫️ Smart City Smog Early Warning &amp; Safe Route System</h1>'
    "<p>SQLite Database-backed air quality monitoring, 7-Day Multi-Step AI forecasting, "
    "and low-smog/fog commuter route recommendations for Multan Outskirts &amp; NFC-IET.</p></div>",
    unsafe_allow_html=True,
)

with st.spinner(f"Querying SQLite database and running AI models for {city}..."):
    summaries = [
        get_area_weekly_forecast(city, a, st.session_state.db_version)
        for a in CITIES[city]
    ]
sel = next(s for s in summaries if s["area"] == area)

multan_summaries = (
    summaries
    if city == "Multan"
    else [get_area_weekly_forecast("Multan", a, st.session_state.db_version) for a in CITIES["Multan"]]
)

# ============================================================================
# PAGE 1: DEDICATED FROM -> TO ROUTE SMOG FINDER PAGE
# ============================================================================
if selected_page == "🛣️ From → To Route Smog Finder":
    st.subheader("🛣️ Smog & Fog-Aware Commuter Route Advisor (Multan Outskirts → City / NFC-IET)")
    st.write(
        "Agar koi **Muzaffargarh, Sher Shah, Bahawalpur Bypass, Shujabad, Khanewal Rd, ya Vehari Rd** se Multan aa raha hai, "
        "toh apni **From** aur **To** location select karein—system tamam possible routes ki Smog, Fog, aur Best Safe Route batayega."
    )

    outskirts_list = list(MULTAN_OUTSKIRTS_FROM.keys())
    city_dest_list = list(MULTAN_CITY_TO.keys())

    col_from, col_to, col_day = st.columns([1.35, 1.35, 0.85])
    with col_from:
        from_loc = st.selectbox("🚩 From (Multan Outskirts / Starting Point)", outskirts_list, index=0)
    with col_to:
        to_loc = st.selectbox("🏁 To (Destination in Multan)", city_dest_list, index=0)
    with col_day:
        st.info(f"📅 Travel Day:\n**{day_options[selected_day]}**")

    evaluated_routes = evaluate_multan_routes(from_loc, to_loc, selected_day, multan_summaries)

    if evaluated_routes:
        best_r = evaluated_routes[0]
        st.success(
            f"✅ **Best Recommended Safe Route:** {best_r['route_name']}  \n"
            f"• **Average Smog:** {best_r['avg_pm25']} µg/m³ ({best_r['status_badge']}) | "
            f"• **Fog & Visibility:** {best_r['fog_status']} (~{best_r['visibility_m']}m) | "
            f"• **Safety Score:** {best_r['safety_score']}/100"
        )

        # Route Comparison Cards
        route_cols = st.columns(len(evaluated_routes))
        for idx, r in enumerate(evaluated_routes):
            with route_cols[idx]:
                border_col = "#10b981" if r["is_best"] else "#ef4444"
                badge_txt = "🏆 BEST SAFE ROUTE (LOWEST SMOG/FOG)" if r["is_best"] else "⚠️ AVOID: HIGH SMOG / DENSE FOG"
                st.markdown(
                    f'<div class="risk-card" style="border-left:6px solid {border_col}">'
                    f'<div class="rc-title">{badge_txt}</div>'
                    f'<div style="font-weight:700; font-size:1.02rem; margin:6px 0; color:#f8fafc;">{r["route_name"]}</div>'
                    f'<div class="rc-extra" style="color:#38bdf8; font-weight:600;">🛣️ {r["road_type"]}</div>'
                    f'<div class="rc-pm" style="margin-top:6px;">Avg PM2.5: <b>{r["avg_pm25"]} µg/m³</b> (Peak: {r["peak_pm25"]} µg/m³)</div>'
                    f'<div class="rc-extra">🌫️ {r["fog_status"]} | Visibility: ~{r["visibility_m"]}m</div>'
                    f'<div class="rc-extra">📏 {r["distance_km"]} km | ⏱️ {r["est_time"]} | 🛡️ Safety: {r["safety_score"]}/100</div>'
                    f'</div>',
                    unsafe_allow_html=True,
                )

        st.write("")
        map_c, table_c = st.columns([1.35, 1])
        with map_c:
            st.markdown("#### 🗺️ Interactive Route Map (Solid Green = Best Route, Dashed Red = High Smog)")
            route_map = build_route_map(evaluated_routes)
            st_folium(
                route_map,
                width=720,
                height=460,
                key=f"route_map_{from_loc}_{to_loc}_{selected_day}",
                returned_objects=[],
            )
        with table_c:
            st.markdown("#### 📍 Checkpoint-by-Checkpoint Smog Breakdown")
            for r in evaluated_routes:
                st.markdown(f"**{r['route_name']}**")
                wp_df = pd.DataFrame(r["waypoints"])[["Checkpoint", "PM2.5", "Status"]]
                st.dataframe(wp_df, hide_index=True, use_container_width=True)

# ============================================================================
# PAGE 2: 7-DAY FORECAST DASHBOARD
# ============================================================================
elif selected_page == "📊 7-Day Smog Forecast":
    st.subheader(f"📅 Full Week (7-Day) Day-Wise Smog Forecast — {area}, {city}")
    render_7day_strip(sel["weekly_plan"])

    st.write("")
    c1, c2, c3 = st.columns(3)
    with c1:
        risk_card("Current Reading", sel["current_lvl"], sel["current_pm"], "Latest DB Entry")
    with c2:
        risk_card(
            f"Selected ({day_options[selected_day]})",
            sel["day_lvl"][selected_day],
            sel["day_pm"][selected_day],
            "AI Forecast",
        )
    with c3:
        week_avg = sum(r["Predicted PM2.5"] for r in sel["weekly_plan"]) / 7
        worst_day = max(sel["weekly_plan"], key=lambda x: x["Predicted PM2.5"])
        risk_card(
            "7-Day Average & Peak",
            sel["day_lvl"][7],
            week_avg,
            f"Peak: {worst_day['Day']} ({worst_day['Predicted PM2.5']:.0f} µg/m³)",
        )

    st.write("")
    g_col, a_col = st.columns([1, 1.3])
    with g_col:
        st.plotly_chart(
            gauge(sel["day_pm"][selected_day], f"PM2.5 — {day_options[selected_day]}"),
            use_container_width=True,
        )
    with a_col:
        lvl = sel["day_lvl"][selected_day]
        L = LEVELS[lvl]
        items = "".join(f"<li>{x}</li>" for x in ADVICE[lvl])
        st.markdown(
            f'<div class="advice" style="border-left:6px solid {L["color"]}">'
            f'<h4>{L["emoji"]} {L["band"]} Alert: {L["name"]} ({day_options[selected_day]})</h4>'
            f"<ul>{items}</ul></div>",
            unsafe_allow_html=True,
        )

    st.subheader("📋 Day-Wise Weekly Forecast Table")
    st.dataframe(
        pd.DataFrame(sel["weekly_plan"]).drop(columns=["Level"]),
        hide_index=True,
        use_container_width=True,
    )

    st.subheader("📈 Historical DB Trend + 7-Day Forecast Curve")
    st.plotly_chart(weekly_trend_chart(sel), use_container_width=True)

# ============================================================================
# PAGE 3: AREA SMOG MAP
# ============================================================================
elif selected_page == "🗺️ City & Outskirts Map":
    st.subheader(f"Smog Risk Across {city} (Including Outskirts) — {day_options[selected_day]}")
    st_folium(
        build_map(summaries, selected_day, day_options[selected_day], area),
        width=1100,
        height=460,
        key=f"area_map_{city}_{selected_day}",
        returned_objects=[],
    )

    comp_rows = []
    for s in summaries:
        comp_rows.append({
            "Area": s["area"],
            "Today": f"{s['day_pm'][0]:.0f} ({LEVELS[s['day_lvl'][0]]['emoji']})",
            "Day +1": f"{s['day_pm'][1]:.0f} ({LEVELS[s['day_lvl'][1]]['emoji']})",
            "Day +3": f"{s['day_pm'][3]:.0f} ({LEVELS[s['day_lvl'][3]]['emoji']})",
            "Day +5": f"{s['day_pm'][5]:.0f} ({LEVELS[s['day_lvl'][5]]['emoji']})",
            "Day +7": f"{s['day_pm'][7]:.0f} ({LEVELS[s['day_lvl'][7]]['emoji']})",
        })
    st.dataframe(pd.DataFrame(comp_rows), hide_index=True, use_container_width=True)

    bar = go.Figure()
    for d_off, col in ((0, "#38bdf8"), (3, "#f59e0b"), (7, "#ef4444")):
        bar.add_trace(go.Bar(
            name=day_options[d_off],
            x=[s["area"] for s in summaries],
            y=[s["day_pm"][d_off] for s in summaries],
            marker_color=col,
        ))
    bar.update_layout(
        barmode="group",
        height=330,
        yaxis_title="PM2.5 (µg/m³)",
        margin=dict(l=10, r=10, t=20, b=10),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(15, 23, 42, 0.55)",
        font=dict(color="#e2e8f0"),
    )
    st.plotly_chart(bar, use_container_width=True)

# ============================================================================
# PAGE 4: DATABASE MANAGER
# ============================================================================
elif selected_page == "🗄️ Database Manager":
    st.subheader(f"🗄️ SQLite Database Manager (`{DB_NAME}`)")
    st.write("Add new sensor/weather readings or update existing values. The AI model retrains automatically from the database.")

    with st.expander("➕ Insert / Update Reading in Database", expanded=True):
        with st.form("db_entry_form"):
            c1, c2, c3 = st.columns(3)
            in_date = c1.date_input("Date", value=datetime.now().date())
            in_hour = c2.slider("Hour (0–23)", 0, 23, datetime.now().hour)
            in_pm25 = c3.number_input("PM2.5 (µg/m³)", 1.0, 900.0, 185.0)

            c4, c5, c6, c7 = st.columns(4)
            in_pm10 = c4.number_input("PM10 (µg/m³)", 1.0, 1200.0, 260.0)
            in_temp = c5.number_input("Temperature (°C)", -5.0, 50.0, 16.5)
            in_hum = c6.number_input("Humidity (%)", 5.0, 100.0, 78.0)
            in_wind = c7.number_input("Wind Speed (km/h)", 0.0, 60.0, 5.5)

            submitted = st.form_submit_button("💾 Save to Database & Retrain 7-Day Model")
            if submitted:
                ts_formatted = f"{in_date.strftime('%Y-%m-%d')} {in_hour:02d}:00:00"
                insert_manual_record(
                    city, area, ts_formatted, in_pm25, in_pm10, in_temp, in_hum, in_wind, 1013.0
                )
                st.cache_resource.clear()
                st.session_state.db_version += 1
                st.success(f"✅ Saved record for {area}, {city} at {ts_formatted} and retrained AI models!")
                st.rerun()

    st.markdown(f"### Recent Database Records for **{area}, {city}**")
    hist_view = sel["bundle"]["hourly_df"].tail(20).iloc[::-1][
        ["timestamp", "pm2_5", "pm10", "temperature_2m", "relative_humidity_2m", "wind_speed_10m"]
    ]
    st.dataframe(hist_view, hide_index=True, use_container_width=True)

# ============================================================================
# PAGE 5: MODEL METRICS & ARCHITECTURE
# ============================================================================
elif selected_page == "🧠 Model & Architecture":
    mt = sel["bundle"]["metrics"]
    st.subheader(f"🧠 7-Day Multi-Step Model Quality — {area}")
    q1, q2, q3, q4 = st.columns(4)
    q1.metric("DB Hourly Rows", f"{mt['hourly_rows']:,}")
    q2.metric("Daily Training Samples", f"{mt['daily_rows']:,}")
    q3.metric("Next-Day Error (MAE)", f"±{mt['mae_day1']:.1f} µg/m³")
    q4.metric("7-Day Risk Accuracy", f"{mt['avg_acc'] * 100:.0f}%")

    st.markdown("""
    ### End-to-End System Flow:
    1. **Outskirts → City Route Smog Finder:** Compares 3 distinct commuter corridors (Inner City Arterial, Cantt Central Link, and Open Agricultural Bypass) from **Muzaffargarh, Sher Shah, Bahawalpur Rd, Shujabad Rd, Khanewal Rd, and Vehari Rd** into **NFC-IET Multan, Nishtar, Cantt, and BZU**.
    2. **SQLite Relational Storage (`smog_database.db`):** Stores hourly air quality and weather readings (`air_quality_history`) along with generated 7-day predictions (`weekly_forecasts`).
    3. **Daily Aggregation & Lag Engineering:** Converts hourly rows into daily summaries and builds `pm25_lag1`, `pm25_lag2`, and `pm25_roll3` features.
    4. **7-Day Multi-Output Forecasting:** A **Random Forest Regressor** forecasts PM2.5 values for **Day +1 through Day +7**, while **7 Random Forest Classifiers** determine daily toxicity levels and confidence scores.
    """)