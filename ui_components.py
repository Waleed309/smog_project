import folium
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from config import LEVELS


def load_css(file_name: str = "styles.css"):
    with open(file_name, "r", encoding="utf-8") as f:
        st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)


def risk_card(title: str, level: int, pm: float, extra: str = ""):
    L = LEVELS[level]
    st.markdown(
        f'<div class="risk-card" style="border-left:6px solid {L["color"]}">'
        f'<div class="rc-title">{title}</div>'
        f'<div class="rc-level" style="color:{L["color"]}">{L["emoji"]} {L["name"]}</div>'
        f'<div class="rc-pm">PM2.5 ≈ {pm:.0f} µg/m³</div>'
        f'<div class="rc-extra">{extra}</div></div>',
        unsafe_allow_html=True,
    )


def render_7day_strip(weekly_plan: list):
    cols = st.columns(7)
    for idx, day_info in enumerate(weekly_plan):
        L = LEVELS[day_info["Level"]]
        with cols[idx]:
            st.markdown(
                f'<div class="day-card" style="border-top:4px solid {L["color"]}">'
                f'<div class="day-card-name">{day_info["Day"][:3].upper()}</div>'
                f'<div class="day-card-date">{day_info["Date"][:6]}</div>'
                f'<div class="day-card-pm" style="color:{L["color"]}">{day_info["Predicted PM2.5"]:.0f}</div>'
                f'<div class="day-card-unit">µg/m³</div>'
                f'<div class="day-card-badge">{L["emoji"]} {L["name"]}</div>'
                f'</div>',
                unsafe_allow_html=True,
            )


def gauge(value: float, title: str) -> go.Figure:
    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=value,
        title={"text": title, "font": {"size": 16, "color": "#cbd5e1"}},
        number={"suffix": " µg/m³", "font": {"size": 28, "color": "#f8fafc"}},
        gauge={
            "axis": {"range": [0, 300], "tickcolor": "#94a3b8", "tickfont": {"color": "#94a3b8"}},
            "bar": {"color": "#38bdf8", "thickness": 0.28},
            "bgcolor": "#1e293b",
            "borderwidth": 1,
            "bordercolor": "rgba(148,163,184,0.2)",
            "steps": [
                {"range": [0, 35.4], "color": "rgba(47, 158, 91, 0.35)"},
                {"range": [35.4, 150.4], "color": "rgba(217, 164, 6, 0.35)"},
                {"range": [150.4, 300], "color": "rgba(214, 69, 69, 0.35)"},
            ],
        },
    ))
    fig.update_layout(
        height=275,
        margin=dict(l=25, r=25, t=55, b=10),
        paper_bgcolor="rgba(0,0,0,0)",
        font={"color": "#e2e8f0"},
    )
    return fig


def weekly_trend_chart(summary: dict) -> go.Figure:
    daily = summary["bundle"]["daily_df"].tail(14)
    plan = summary["weekly_plan"]

    last_date = daily["date"].iloc[-1]
    future_dates = [last_date] + [last_date + pd.Timedelta(days=i + 1) for i in range(7)]
    future_pms = [float(daily["pm2_5"].iloc[-1])] + [r["Predicted PM2.5"] for r in plan]

    top = max(200, float(daily["pm2_5"].max()) * 1.15, max(future_pms) * 1.15)
    fig = go.Figure()
    fig.add_hrect(y0=0, y1=35.4, fillcolor="#10b981", opacity=0.08, line_width=0)
    fig.add_hrect(y0=35.4, y1=150.4, fillcolor="#f59e0b", opacity=0.08, line_width=0)
    fig.add_hrect(y0=150.4, y1=top, fillcolor="#ef4444", opacity=0.08, line_width=0)

    fig.add_trace(go.Scatter(
        x=daily["date"],
        y=daily["pm2_5"],
        name="Database History (Daily Avg)",
        mode="lines+markers",
        line=dict(color="#38bdf8", width=3),
        marker=dict(size=7, color="#38bdf8"),
    ))
    fig.add_trace(go.Scatter(
        x=future_dates,
        y=future_pms,
        name="7-Day AI Forecast",
        mode="lines+markers",
        line=dict(color="#f43f5e", width=3.5, dash="dash"),
        marker=dict(size=9, color="#f43f5e", symbol="diamond"),
    ))
    fig.update_layout(
        height=390,
        margin=dict(l=15, r=15, t=25, b=15),
        yaxis_title="PM2.5 (µg/m³)",
        yaxis_range=[0, top],
        xaxis=dict(gridcolor="rgba(148,163,184,0.12)", color="#94a3b8"),
        yaxis=dict(gridcolor="rgba(148,163,184,0.12)", color="#94a3b8"),
        legend=dict(orientation="h", y=1.12, font=dict(color="#e2e8f0")),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(15, 23, 42, 0.55)",
        font=dict(color="#e2e8f0"),
    )
    return fig


def build_map(summaries: list, day_offset: int, label: str, selected_area: str):
    lat0 = float(np.mean([s["lat"] for s in summaries]))
    lon0 = float(np.mean([s["lon"] for s in summaries]))
    m = folium.Map(location=[lat0, lon0], zoom_start=11, tiles="OpenStreetMap")

    for s in summaries:
        lvl = s["day_lvl"][day_offset]
        pm = s["day_pm"][day_offset]
        L = LEVELS[lvl]
        popup = (
            f"<b>{s['area']}</b><br>{L['emoji']} {L['name']} ({L['band']})<br>"
            f"PM2.5 ≈ <b>{pm:.0f} µg/m³</b><br>{label}"
        )
        folium.Circle(
            [s["lat"], s["lon"]],
            radius=1500,
            color=L["color"],
            weight=0,
            fill=True,
            fill_color=L["color"],
            fill_opacity=0.25,
        ).add_to(m)
        folium.CircleMarker(
            [s["lat"], s["lon"]],
            radius=13 if s["area"] == selected_area else 9,
            color="#111827" if s["area"] == selected_area else L["color"],
            weight=3,
            fill=True,
            fill_color=L["color"],
            fill_opacity=0.95,
            popup=folium.Popup(popup, max_width=260),
            tooltip=f"{s['area']}: {L['name']} ({pm:.0f} µg/m³)",
        ).add_to(m)
    return m


def build_route_map(evaluated_routes: list):
    """Draws Best Recommended Route (Solid Green) vs Alternate High-Smog Routes (Dashed Red/Amber)."""
    all_pts = [wp for r in evaluated_routes for wp in r["waypoints"]]
    lat0 = float(np.mean([p["lat"] for p in all_pts]))
    lon0 = float(np.mean([p["lon"] for p in all_pts]))

    m = folium.Map(location=[lat0, lon0], zoom_start=11, tiles="OpenStreetMap")

    # Draw non-best routes first so the Best Green Route appears clearly on top
    for r in reversed(evaluated_routes):
        coords = [(wp["lat"], wp["lon"]) for wp in r["waypoints"]]
        is_best = r["is_best"]
        line_color = "#10b981" if is_best else "#ef4444"

        folium.PolyLine(
            locations=coords,
            color=line_color,
            weight=8 if is_best else 5,
            opacity=0.95 if is_best else 0.72,
            dash_array=None if is_best else "10, 10",
            tooltip=f"{'✅ BEST ROUTE: ' if is_best else '⚠️ HIGH SMOG/FOG: '}{r['route_name']} (Avg PM2.5: {r['avg_pm25']} µg/m³)",
        ).add_to(m)

        for idx, wp in enumerate(r["waypoints"]):
            L = LEVELS[wp["Level"]]
            # Highlight Origin (Start) and Destination (End) with clear pins
            if idx == 0:
                folium.Marker(
                    location=(wp["lat"], wp["lon"]),
                    popup=f"<b>🚩 START: {wp['Checkpoint']}</b><br>PM2.5: {wp['PM2.5']} µg/m³",
                    tooltip=f"🚩 START: {wp['Checkpoint']}",
                    icon=folium.Icon(color="blue", icon="play", prefix="fa"),
                ).add_to(m)
            elif idx == len(r["waypoints"]) - 1:
                folium.Marker(
                    location=(wp["lat"], wp["lon"]),
                    popup=f"<b>🏁 DESTINATION: {wp['Checkpoint']}</b><br>PM2.5: {wp['PM2.5']} µg/m³",
                    tooltip=f"🏁 DESTINATION: {wp['Checkpoint']}",
                    icon=folium.Icon(color="green", icon="flag-checkered", prefix="fa"),
                ).add_to(m)
            else:
                folium.CircleMarker(
                    location=(wp["lat"], wp["lon"]),
                    radius=8,
                    color="#111827",
                    weight=2,
                    fill=True,
                    fill_color=L["color"],
                    fill_opacity=0.95,
                    popup=f"<b>{wp['Checkpoint']}</b><br>PM2.5: {wp['PM2.5']} µg/m³<br>{wp['Status']}",
                    tooltip=f"{wp['Checkpoint']}: {wp['PM2.5']} µg/m³",
                ).add_to(m)

    # Auto-fit map bounds to show the entire route from outskirts to city
    lats = [p["lat"] for p in all_pts]
    lons = [p["lon"] for p in all_pts]
    m.fit_bounds([[min(lats), min(lons)], [max(lats), max(lons)]])
    return m