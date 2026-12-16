import numpy as np
import pandas as pd


def compute_wallin_dsv(humid_hours: int, mean_humid_temp_c: float) -> int:
    """
    Wallin (1962) / BLITECAST daily Disease Severity Value (DSV: 0-4) for Phytophthora infestans.
    Based on duration of RH >= 90% and mean temperature during the humid period.
    """
    if pd.isna(mean_humid_temp_c) or humid_hours < 10:
        return 0

    t = float(mean_humid_temp_c)
    h = int(humid_hours)

    if 7.2 <= t <= 11.6:
        if h >= 25:
            return 4
        if h >= 22:
            return 3
        if h >= 19:
            return 2
        if h >= 16:
            return 1
        return 0
    elif 11.7 <= t <= 15.0:
        if h >= 22:
            return 4
        if h >= 19:
            return 3
        if h >= 16:
            return 2
        if h >= 13:
            return 1
        return 0
    elif 15.1 <= t <= 26.6:
        if h >= 19:
            return 4
        if h >= 16:
            return 3
        if h >= 13:
            return 2
        if h >= 10:
            return 1
        return 0
    return 0


def compute_daily_blight_risk(hourly_df: pd.DataFrame) -> pd.DataFrame:
    """
    Aggregate hourly weather data into daily epidemiological risk metrics:
    - Classic Smith Period (2 consecutive days: Tmin >= 10C and >= 11h RH >= 90%)
    - Modern Hutton Criteria (2 consecutive days: Tmin >= 10C and >= 6h RH >= 90%)
    - Wallin Disease Severity Value (DSV 0-4)
    - Cumulative DSV (per district & season) and BLITECAST First Spray Trigger (Cum DSV >= 18)
    """
    df = hourly_df.copy()
    df["datetime"] = pd.to_datetime(df["datetime"])
    df["date"] = df["datetime"].dt.normalize()
    df["is_humid"] = df["rh_pct"] >= 90.0
    df["humid_temp"] = df["temp_c"].where(df["is_humid"])

    group_cols = ["district", "date"]
    if "season" in df.columns:
        group_cols = ["district", "season", "date"]

    daily = (
        df.groupby(group_cols, as_index=False)
        .agg(
            lat=("lat", "first"),
            lon=("lon", "first"),
            t_min=("temp_c", "min"),
            t_mean=("temp_c", "mean"),
            t_max=("temp_c", "max"),
            rh_mean=("rh_pct", "mean"),
            rh_max=("rh_pct", "max"),
            humid_hours=("is_humid", "sum"),
            mean_humid_temp=("humid_temp", "mean"),
            precip_mm=("precip_mm", "sum"),
        )
        .sort_values(group_cols)
        .reset_index(drop=True)
    )

    daily["wallin_dsv"] = [
        compute_wallin_dsv(h, t)
        for h, t in zip(daily["humid_hours"], daily["mean_humid_temp"])
    ]

    # Single-day thresholds for Smith (11h) and Hutton (6h)
    daily["smith_day"] = (daily["t_min"] >= 10.0) & (daily["humid_hours"] >= 11)
    daily["hutton_day"] = (daily["t_min"] >= 10.0) & (daily["humid_hours"] >= 6)

    # 2 consecutive days = Full Period
    partition_cols = ["district", "season"] if "season" in daily.columns else ["district"]
    daily["smith_period"] = daily.groupby(partition_cols)["smith_day"].transform(
        lambda s: s & s.shift(1, fill_value=False)
    )
    daily["hutton_period"] = daily.groupby(partition_cols)["hutton_day"].transform(
        lambda s: s & s.shift(1, fill_value=False)
    )

    daily["cum_dsv"] = daily.groupby(partition_cols)["wallin_dsv"].cumsum()
    daily["blitecast_trigger"] = daily["cum_dsv"] >= 18

    # Daily Risk Level for map & alert dashboard
    def classify_risk(row):
        if row["smith_period"] or row["wallin_dsv"] >= 3:
            return "High"
        if row["hutton_period"] or row["wallin_dsv"] >= 1:
            return "Moderate"
        return "Low"

    daily["risk_level"] = daily.apply(classify_risk, axis=1)
    return daily
