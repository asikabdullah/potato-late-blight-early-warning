from pathlib import Path
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src.epidemiology import compute_daily_blight_risk
from src.fetch_weather import DISTRICTS, fetch_live_7day_forecast

BASE_DIR = Path(__file__).resolve().parent
DAILY_HIST_PATH = BASE_DIR / "data" / "daily_late_blight_risk_2015_2025.csv"
SUMMARY_PATH = BASE_DIR / "data" / "season_summary_2015_2025.csv"

st.set_page_config(
    page_title="Bangladesh Potato Late Blight Early Warning",
    page_icon="🥔",
    layout="wide",
)

st.title("🥔 Bangladesh Potato Late Blight (*Phytophthora infestans*) Early Warning System")
st.caption(
    "Epidemiological Risk Modeling (Smith Period • Hutton Criteria • Wallin DSV / BLITECAST) | "
    "ERA5 10-Season Climatology + Live 7-Day Forecast | Companion to Crop Disease Inspector"
)


@st.cache_data(ttl=3600)
def load_live_forecast():
    hourly = fetch_live_7day_forecast()
    daily = compute_daily_blight_risk(hourly)
    return hourly, daily


@st.cache_data
def load_historical():
    daily = pd.read_csv(DAILY_HIST_PATH, parse_dates=["date"])
    summary = pd.read_csv(SUMMARY_PATH, parse_dates=["first_spray_date"])
    return daily, summary


tab1, tab2, tab3 = st.tabs(
    [
        "🚨 Live 7-Day Early Warning",
        "📊 10-Season Historical Risk (2015–2025)",
        "🧬 Plant Pathology Methodology",
    ]
)

# ======================== TAB 1: LIVE 7-DAY FORECAST ========================
with tab1:
    st.subheader("Live 7-Day Late Blight Risk Forecast (Open-Meteo Hourly Weather)")
    try:
        hourly_live, daily_live = load_live_forecast()
    except Exception as exc:
        st.error(f"Could not fetch live forecast right now: {exc}")
        st.stop()

    dist_summary = (
        daily_live.groupby("district", as_index=False)
        .agg(
            lat=("lat", "first"),
            lon=("lon", "first"),
            dsv_7day=("wallin_dsv", "sum"),
            max_humid_hrs=("humid_hours", "max"),
            hutton_days=("hutton_period", "sum"),
            smith_days=("smith_period", "sum"),
            min_temp=("t_min", "min"),
            rain_mm=("precip_mm", "sum"),
        )
    )

    def overall_alert(row):
        if row["smith_days"] >= 1 or row["dsv_7day"] >= 10:
            return "High Alert"
        if row["hutton_days"] >= 1 or row["dsv_7day"] >= 4:
            return "Moderate"
        return "Low Risk"

    dist_summary["alert_status"] = dist_summary.apply(overall_alert, axis=1)
    dist_summary["marker_size"] = dist_summary["dsv_7day"].clip(lower=2) * 3 + 12

    # KPI Row
    cols = st.columns(4)
    for col, dist in zip(cols, ["Rangpur", "Dinajpur", "Bogura", "Munshiganj"]):
        row = dist_summary[dist_summary["district"] == dist].iloc[0]
        badge = "🔴" if row["alert_status"] == "High Alert" else ("🟠" if row["alert_status"] == "Moderate" else "🟢")
        col.metric(
            label=f"{badge} {dist}",
            value=row["alert_status"],
            delta=f"DSV: {int(row['dsv_7day'])} | RH≥90%: {int(row['max_humid_hrs'])}h",
        )

    map_col, detail_col = st.columns([1.15, 1.0])

    with map_col:
        color_map = {"High Alert": "#e53935", "Moderate": "#fb8c00", "Low Risk": "#43a047"}
        scatter_fn = px.scatter_map if hasattr(px, "scatter_map") else px.scatter_mapbox
        style_kw = {"map_style": "open-street-map"} if hasattr(px, "scatter_map") else {"mapbox_style": "open-street-map"}
        fig_map = scatter_fn(
            dist_summary,
            lat="lat",
            lon="lon",
            color="alert_status",
            color_discrete_map=color_map,
            size="marker_size",
            size_max=28,
            hover_name="district",
            hover_data={
                "dsv_7day": True,
                "max_humid_hrs": True,
                "hutton_days": True,
                "smith_days": True,
                "lat": False,
                "lon": False,
                "marker_size": False,
            },
            zoom=6.2,
            center={"lat": 24.75, "lon": 89.55},
            title="Live 7-Day District Risk Map (Major Potato Belt)",
            **style_kw,
        )
        fig_map.update_layout(margin={"r": 0, "t": 40, "l": 0, "b": 0}, height=440)
        st.plotly_chart(fig_map, use_container_width=True)

    with detail_col:
        selected_dist = st.selectbox(
            "বিস্তারিত ৭ দিনের আবহাওয়া দেখতে জেলা নির্বাচন করুন:",
            options=["Rangpur", "Dinajpur", "Bogura", "Munshiganj"],
        )
        sub_daily = daily_live[daily_live["district"] == selected_dist]
        fig_dsv = px.bar(
            sub_daily,
            x="date",
            y="wallin_dsv",
            color="risk_level",
            color_discrete_map={"High": "#e53935", "Moderate": "#fb8c00", "Low": "#43a047"},
            labels={"date": "Date", "wallin_dsv": "Daily Wallin DSV (0–4)"},
            title=f"{selected_dist}: Daily Wallin Disease Severity Values (Next 7 Days)",
        )
        fig_dsv.update_yaxes(range=[0, 4.5])
        fig_dsv.update_layout(height=370)
        st.plotly_chart(fig_dsv, use_container_width=True)

    # Hourly Temp + RH Chart
    sub_hourly = hourly_live[hourly_live["district"] == selected_dist]
    fig_hr = go.Figure()
    fig_hr.add_trace(
        go.Scatter(x=sub_hourly["datetime"], y=sub_hourly["rh_pct"], name="Relative Humidity (%)", line=dict(color="#1e88e5"))
    )
    fig_hr.add_trace(
        go.Scatter(x=sub_hourly["datetime"], y=sub_hourly["temp_c"], name="Temperature (°C)", yaxis="y2", line=dict(color="#e53935"))
    )
    fig_hr.add_hline(y=90, line_dash="dash", line_color="#1565c0", annotation_text="90% RH Blight Threshold")
    fig_hr.update_layout(
        title=f"{selected_dist}: Hourly Temperature & Relative Humidity (7-Day Forecast)",
        yaxis=dict(title="Relative Humidity (%)", range=[0, 105]),
        yaxis2=dict(title="Temperature (°C)", overlaying="y", side="right"),
        height=350,
    )
    st.plotly_chart(fig_hr, use_container_width=True)

    sel_row = dist_summary[dist_summary["district"] == selected_dist].iloc[0]
    if sel_row["alert_status"] == "High Alert":
        st.error(
            f"**{selected_dist} — High Late Blight Alert:** অনুকূল আর্দ্র ও শীতল আবহাওয়া পূর্বাভাস পাওয়া গেছে। "
            "সিস্টেমিক ছত্রাকনাশক (যেমন Cymoxanil + Mancozeb বা Dimethomorph + Mancozeb) স্প্রে করার প্রস্তুতি নিন এবং প্রতিদিন মাঠ পর্যবেক্ষণ করুন।"
        )
    elif sel_row["alert_status"] == "Moderate":
        st.warning(
            f"**{selected_dist} — Moderate Watch:** কুয়াশা বা শিশিরের কারণে আর্দ্রতা বাড়ছে। "
            "প্রতিরোধমূলক স্প্রে (Mancozeb @ 2 g/L) ও নিয়মিত স্কাউটিং বজায় রাখুন।"
        )
    else:
        st.success(
            f"**{selected_dist} — Low Risk:** আগামী ৭ দিনে লেট ব্লাইট বিস্তারের অনুকূল আবহাওয়া কম। নিয়মিত পর্যবেক্ষণ চালিয়ে যান।"
        )

# ======================== TAB 2: 10-SEASON HISTORICAL ========================
with tab2:
    st.subheader("10-Season Historical Late Blight Risk (2015–16 to 2024–25 ERA5 Hourly Data)")
    if not DAILY_HIST_PATH.exists():
        st.warning("Historical summary CSV not found yet. Run `python -m src.analyze_historical`.")
    else:
        hist_daily, hist_summary = load_historical()

        c1, c2 = st.columns(2)
        with c1:
            fig_trend = px.line(
                hist_summary.sort_values("season"),
                x="season",
                y="total_dsv",
                color="district",
                markers=True,
                title="Total Seasonal Wallin DSV by District (2015–2025)",
                labels={"total_dsv": "Total Seasonal DSV", "season": "Rabi Season"},
            )
            fig_trend.add_hline(y=18, line_dash="dash", annotation_text="BLITECAST Trigger (DSV=18)")
            st.plotly_chart(fig_trend, use_container_width=True)

        with c2:
            avg_dist = (
                hist_summary.groupby("district", as_index=False)[["total_dsv", "hutton_days", "smith_days", "days_from_nov1"]]
                .mean()
                .round(1)
            )
            fig_bar = px.bar(
                avg_dist.melt(id_vars="district", value_vars=["hutton_days", "smith_days"]),
                x="district",
                y="value",
                color="variable",
                barmode="group",
                title="Mean Annual High-Risk Days: Hutton Criteria (6h) vs Classic Smith Period (11h)",
                labels={"value": "Mean Days per Rabi Season", "variable": "Criterion"},
            )
            st.plotly_chart(fig_bar, use_container_width=True)

        # Weekly Risk Calendar Heatmap
        hist_daily["rabi_day"] = (
            hist_daily["date"] - pd.to_datetime(hist_daily["season"].str.slice(0, 4) + "-11-01")
        ).dt.days
        hist_daily["rabi_week"] = (hist_daily["rabi_day"] // 7) + 1
        wk_df = hist_daily[hist_daily["rabi_week"].between(1, 19)]
        week_labels = [
            (pd.Timestamp("2024-11-01") + pd.Timedelta(days=(w - 1) * 7)).strftime("%b %d")
            for w in range(1, 20)
        ]
        pivot = wk_df.pivot_table(index="district", columns="rabi_week", values="wallin_dsv", aggfunc="mean")
        pivot = pivot.reindex(["Rangpur", "Dinajpur", "Bogura", "Munshiganj"])
        pivot.columns = week_labels

        fig_hm = px.imshow(
            pivot,
            text_auto=".2f",
            color_continuous_scale="YlOrRd",
            aspect="auto",
            title="Weekly Late Blight Risk Calendar (Mean Daily Wallin DSV, Nov–Mar)",
            labels={"x": "Rabi Season Week Starting", "y": "District", "color": "Mean Daily DSV"},
        )
        st.plotly_chart(fig_hm, use_container_width=True)

        st.markdown("#### 10-Season District Summary Table")
        st.dataframe(
            avg_dist.rename(
                columns={
                    "district": "District",
                    "total_dsv": "Mean Seasonal DSV",
                    "hutton_days": "Mean Hutton Days/Season",
                    "smith_days": "Mean Smith Days/Season",
                    "days_from_nov1": "Mean Days from Nov 1 to DSV=18",
                }
            ),
            use_container_width=True,
            hide_index=True,
        )

# ======================== TAB 3: METHODOLOGY ========================
with tab3:
    st.subheader("Plant Pathology Epidemiological Models Implemented")
    st.markdown(
        """
        *Phytophthora infestans* (causal oomycete of Potato Late Blight) requires cool temperatures and prolonged leaf wetness / high relative humidity (≥ 90%) for sporangia germination and infection.

        1. **Classic Smith Period (1956):** Two consecutive days with daily minimum temperature **≥ 10 °C** and at least **11 hours** of Relative Humidity **≥ 90%**.
        2. **Modern Hutton Criteria (2017):** Updated threshold for aggressive modern *P. infestans* genotypes — two consecutive days with daily minimum temperature **≥ 10 °C** and at least **6 hours** of RH **≥ 90%**.
        3. **Wallin Disease Severity Values (DSV, 0–4) & BLITECAST Trigger:** Daily severity points based on consecutive/daily hours with RH ≥ 90% and mean temperature during humid hours. Once **Cumulative DSV reaches 18**, the first protective fungicide spray is triggered.

        ---
        **Ecosystem Link:** Already spotting suspicious lesions in the field? Diagnose them with Grad-CAM & lesion severity % using the companion app:
        👉 [Crop Disease Inspector (Rice & Potato)](https://crop-disease-inspector.streamlit.app)
        """
    )
