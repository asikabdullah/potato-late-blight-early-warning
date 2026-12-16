from pathlib import Path
import time
import pandas as pd
import requests

DISTRICTS = {
    "Munshiganj": {"lat": 23.5422, "lon": 90.5305, "division": "Dhaka"},
    "Bogura": {"lat": 24.8465, "lon": 89.3773, "division": "Rajshahi"},
    "Rangpur": {"lat": 25.7439, "lon": 89.2752, "division": "Rangpur"},
    "Dinajpur": {"lat": 25.6217, "lon": 88.6355, "division": "Rangpur"},
}

ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"


def fetch_historical_era5(
    start_date: str = "2015-11-01",
    end_date: str = "2025-03-15",
    output_dir: Path | None = None,
) -> pd.DataFrame:
    """Fetch hourly ERA5 weather (temperature, RH, dew point, precipitation) via Open-Meteo Archive API."""
    frames = []
    for district, coords in DISTRICTS.items():
        params = {
            "latitude": coords["lat"],
            "longitude": coords["lon"],
            "start_date": start_date,
            "end_date": end_date,
            "hourly": "temperature_2m,relative_humidity_2m,dew_point_2m,precipitation",
            "timezone": "Asia/Dhaka",
        }
        resp = requests.get(ARCHIVE_URL, params=params, timeout=60)
        resp.raise_for_status()
        payload = resp.json()["hourly"]

        df = pd.DataFrame(
            {
                "datetime": pd.to_datetime(payload["time"]),
                "district": district,
                "lat": coords["lat"],
                "lon": coords["lon"],
                "temp_c": payload["temperature_2m"],
                "rh_pct": payload["relative_humidity_2m"],
                "dew_point_c": payload["dew_point_2m"],
                "precip_mm": payload["precipitation"],
            }
        )
        # Keep Bangladesh Rabi potato season (Nov 1 - Mar 15)
        month = df["datetime"].dt.month
        day = df["datetime"].dt.day
        is_rabi = (month >= 11) | (month <= 2) | ((month == 3) & (day <= 15))
        df = df.loc[is_rabi].copy()

        # Assign Rabi season label (e.g., Nov 2024 - Mar 2025 -> "2024-25")
        start_year = df["datetime"].dt.year.where(df["datetime"].dt.month >= 11, df["datetime"].dt.year - 1)
        df["season"] = start_year.astype(str) + "-" + ((start_year + 1) % 100).astype(str).str.zfill(2)

        frames.append(df)
        time.sleep(0.3)

    combined = pd.concat(frames, ignore_index=True)
    if output_dir is not None:
        output_dir.mkdir(parents=True, exist_ok=True)
        out_path = output_dir / "bangladesh_potato_rabi_hourly_era5.csv"
        combined.to_csv(out_path, index=False)
    return combined


def fetch_live_7day_forecast() -> pd.DataFrame:
    """Fetch live 7-day hourly forecast for all 4 potato-growing districts via Open-Meteo Forecast API."""
    frames = []
    for district, coords in DISTRICTS.items():
        params = {
            "latitude": coords["lat"],
            "longitude": coords["lon"],
            "hourly": "temperature_2m,relative_humidity_2m,dew_point_2m,precipitation",
            "forecast_days": 7,
            "timezone": "Asia/Dhaka",
        }
        resp = requests.get(FORECAST_URL, params=params, timeout=30)
        resp.raise_for_status()
        payload = resp.json()["hourly"]

        df = pd.DataFrame(
            {
                "datetime": pd.to_datetime(payload["time"]),
                "district": district,
                "lat": coords["lat"],
                "lon": coords["lon"],
                "temp_c": payload["temperature_2m"],
                "rh_pct": payload["relative_humidity_2m"],
                "dew_point_c": payload["dew_point_2m"],
                "precip_mm": payload["precipitation"],
            }
        )
        frames.append(df)
    return pd.concat(frames, ignore_index=True)


if __name__ == "__main__":
    base_dir = Path(__file__).resolve().parent.parent
    df_hist = fetch_historical_era5(output_dir=base_dir / "data")
    print(f"Saved {len(df_hist):,} hourly rows across {df_hist['district'].nunique()} districts and {df_hist['season'].nunique()} Rabi seasons.")
