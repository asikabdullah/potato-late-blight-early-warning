from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

from src.epidemiology import compute_daily_blight_risk


def run_historical_analysis():
    base_dir = Path(__file__).resolve().parent.parent
    data_path = base_dir / "data" / "bangladesh_potato_rabi_hourly_era5.csv"
    assets_dir = base_dir / "assets"
    assets_dir.mkdir(parents=True, exist_ok=True)

    hourly = pd.read_csv(data_path, parse_dates=["datetime"])
    daily = compute_daily_blight_risk(hourly)

    # Save processed daily dataset for fast Streamlit loading
    daily_out = base_dir / "data" / "daily_late_blight_risk_2015_2025.csv"
    daily.to_csv(daily_out, index=False)

    # 1. Summary by district & season
    summary = (
        daily.groupby(["district", "season"], as_index=False)
        .agg(
            total_dsv=("wallin_dsv", "sum"),
            smith_days=("smith_period", "sum"),
            hutton_days=("hutton_period", "sum"),
            high_risk_days=("risk_level", lambda s: (s == "High").sum()),
            mean_tmin=("t_min", "mean"),
            mean_rh=("rh_mean", "mean"),
        )
    )

    # Find first BLITECAST trigger date (Cum DSV >= 18) per district & season
    triggers = (
        daily[daily["blitecast_trigger"]]
        .groupby(["district", "season"], as_index=False)
        .first()[["district", "season", "date"]]
        .rename(columns={"date": "first_spray_date"})
    )
    # Compute days since Nov 1 of that season
    season_start = pd.to_datetime(triggers["season"].str.slice(0, 4) + "-11-01")
    triggers["days_from_nov1"] = (triggers["first_spray_date"] - season_start).dt.days
    summary = summary.merge(triggers, on=["district", "season"], how="left")
    summary.to_csv(base_dir / "data" / "season_summary_2015_2025.csv", index=False)

    print("=== 10-Season Average Summary by District ===")
    print(
        summary.groupby("district")[["total_dsv", "hutton_days", "smith_days", "days_from_nov1"]]
        .mean()
        .round(1)
    )

    # --- Chart 1: Weekly Risk Calendar Heatmap (Nov - Mar) ---
    daily["rabi_day"] = (
        daily["date"] - pd.to_datetime(daily["season"].str.slice(0, 4) + "-11-01")
    ).dt.days
    daily["rabi_week"] = (daily["rabi_day"] // 7) + 1
    daily = daily[daily["rabi_week"].between(1, 19)]

    week_labels = [
        (pd.Timestamp("2024-11-01") + pd.Timedelta(days=(w - 1) * 7)).strftime("%b %d")
        for w in range(1, 20)
    ]
    pivot = daily.pivot_table(
        index="district", columns="rabi_week", values="wallin_dsv", aggfunc="mean"
    )
    pivot = pivot.reindex(["Rangpur", "Dinajpur", "Bogura", "Munshiganj"])

    sns.set_theme(style="whitegrid")
    fig, ax = plt.subplots(figsize=(13, 4.5))
    sns.heatmap(
        pivot,
        cmap="YlOrRd",
        annot=True,
        fmt=".2f",
        linewidths=0.5,
        cbar_kws={"label": "Mean Daily Wallin DSV (0–4)"},
        ax=ax,
    )
    ax.set_xticklabels(week_labels, rotation=45, ha="right")
    ax.set_xlabel("Rabi Season Week Starting (Nov – Mar)")
    ax.set_ylabel("Potato-Growing District")
    ax.set_title(
        "Potato Late Blight Risk Calendar in Bangladesh (2015–2025 ERA5 Hourly Data)",
        fontsize=13,
        fontweight="bold",
        pad=12,
    )
    plt.tight_layout()
    plt.savefig(assets_dir / "weekly_blight_risk_heatmap.png", dpi=160)
    plt.close()

    # --- Chart 2: 10-Season Trend of Cumulative Wallin DSV ---
    fig, ax = plt.subplots(figsize=(11, 5))
    palette = {"Rangpur": "#d62728", "Dinajpur": "#ff7f0e", "Bogura": "#2ca02c", "Munshiganj": "#1f77b4"}
    for dist in ["Rangpur", "Dinajpur", "Bogura", "Munshiganj"]:
        sub = summary[summary["district"] == dist].sort_values("season")
        ax.plot(sub["season"], sub["total_dsv"], marker="o", linewidth=2.2, label=dist, color=palette[dist])
    ax.axhline(18, color="gray", linestyle="--", linewidth=1.2, label="BLITECAST First Spray Trigger (DSV = 18)")
    ax.set_title(
        "Seasonal Potato Late Blight Pressure (Total Wallin DSV, 2015–16 to 2024–25)",
        fontsize=13,
        fontweight="bold",
        pad=12,
    )
    ax.set_xlabel("Rabi Potato Season")
    ax.set_ylabel("Total Seasonal Wallin DSV")
    ax.tick_params(axis="x", rotation=30)
    ax.legend(frameon=True)
    plt.tight_layout()
    plt.savefig(assets_dir / "seasonal_dsv_trend.png", dpi=160)
    plt.close()

    print("Saved charts to:", assets_dir)


if __name__ == "__main__":
    run_historical_analysis()
