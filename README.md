# 🥔 Bangladesh Potato Late Blight (*Phytophthora infestans*) Early Warning System

[![Streamlit App](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://potato-blight-warning-bd.streamlit.app/)

🔗 **Live Early Warning Dashboard:** **[https://potato-blight-warning-bd.streamlit.app](https://potato-blight-warning-bd.streamlit.app)**

An epidemiological weather-risk modeling and live 7-day early warning dashboard for **Potato Late Blight** across Bangladesh's top 4 potato-producing districts (**Munshiganj, Bogura, Rangpur, and Dinajpur**).

Powered by **10 Rabi seasons (2015–16 to 2024–25)** of hourly **ERA5** reanalysis weather data (`129,888` hourly observations) and **live 7-day hourly forecasts** via the Open-Meteo API.

---

## Key Epidemiological Findings (2015–2025)

### 1. Weekly Risk Calendar (Nov – Mar)
![Weekly Late Blight Risk Heatmap](assets/weekly_blight_risk_heatmap.png)

### 2. 10-Season Late Blight Pressure Trend (Wallin DSV)
![Seasonal DSV Trend](assets/seasonal_dsv_trend.png)

### 10-Season District Summary
| District | Mean Seasonal Wallin DSV | Mean Hutton Days/Season (6h RH≥90%) | Mean Classic Smith Days/Season (11h RH≥90%) | Mean Days from Nov 1 to BLITECAST Trigger (DSV=18) |
| :--- | :---: | :---: | :---: | :---: |
| **Munshiganj** | **40.3** | **69.3** | **12.7** | **48.9** (~Dec 20) |
| **Bogura** | 23.2 | 49.2 | 8.6 | 51.8 (~Dec 23) |
| **Rangpur** | 18.9 | 50.8 | 8.3 | 81.2 (~Jan 21) |
| **Dinajpur** | 14.2 | 40.5 | 7.7 | 82.2 (~Jan 22) |

- **Riverine vs. Northern Belt:** Munshiganj averaged the highest seasonal pressure (40.3 DSV) because winter night temperatures frequently remain in the optimal *P. infestans* sporulation window alongside prolonged humidity, whereas northern districts (Rangpur/Dinajpur) experience colder January spells (<10 °C) that delay early DSV accumulation.
- **Recent Shift (2023–25):** In both **2023–24** and **2024–25**, Rangpur (32 and 25 DSV) and Dinajpur (24 and 19 DSV) exceeded the BLITECAST threshold and surpassed Munshiganj.
- **Peak Risk Windows:** Across all four districts, risk peaks sharply in **early-to-mid December (Dec 6 – Dec 27)**, with a secondary northern window in **early-to-mid January (Jan 3 – Jan 17)**.

---

## Plant Pathology Models Implemented
1. **Classic Smith Period (1956):** 2 consecutive days with daily $T_{\min} \ge 10^\circ\text{C}$ and $\ge 11$ hours of $\text{RH} \ge 90\%$.
2. **Modern Hutton Criteria (2017):** 2 consecutive days with daily $T_{\min} \ge 10^\circ\text{C}$ and $\ge 6$ hours of $\text{RH} \ge 90\%$.
3. **Wallin Disease Severity Values (DSV, 0–4) & BLITECAST Trigger:** Daily severity accumulation based on humid duration ($\text{RH} \ge 90\%$) and mean temperature during humid hours; triggers the first protective spray alert at **Cumulative DSV = 18**.

## Data Sources & Study Locations

| Component | Source | Variables & Resolution |
| :--- | :--- | :--- |
| **Historical Weather (2015–2025)** | [ECMWF ERA5 Reanalysis](https://cds.climate.copernicus.eu/) via [Open-Meteo Historical Weather API](https://open-meteo.com/en/docs/historical-weather-api) | Hourly 2m temperature (`temperature_2m`), relative humidity (`relative_humidity_2m`), dew point (`dew_point_2m`), and precipitation (`precipitation`), Nov 1 – Mar 15 (`Asia/Dhaka` timezone), `129,888` rows total |
| **Live 7-Day Forecast** | [Open-Meteo Weather Forecast API](https://open-meteo.com/en/docs) | Real-time hourly temperature, relative humidity, dew point, and precipitation for the next 7 days |
| **District Coordinates** | Munshiganj (`23.54°N, 90.53°E`), Bogura (`24.85°N, 89.38°E`), Rangpur (`25.74°N, 89.28°E`), Dinajpur (`25.62°N, 88.64°E`) | Major Rabi potato-producing belt of Bangladesh |

## Scientific References
- **Smith, L. P. (1956).** Potato blight forecasting by 90 per cent humidity criteria. *Plant Pathology*, 5(3), 83–87.
- **Wallin, J. R. (1962).** Summary of recent progress in predicting late blight epidemics in United States and Canada. *American Potato Journal*, 39(8), 306–312.
- **Krause, R. A., Massie, L. B., & Hyre, R. A. (1975).** BLITECAST: A computerized forecast of potato late blight. *Plant Disease Reporter*, 59(2), 95–98.
- **Hutton Criteria (2017).** James Hutton Institute / AHDB updated late blight risk threshold (6h RH ≥ 90% and $T_{\min} \ge 10^\circ\text{C}$ over 2 consecutive days).

## Limitations
- ERA5 reanalysis represents grid-cell weather rather than exact canopy-level leaf wetness microclimate.
- Weather-driven risk indices indicate *environmental favourability*, not confirmed field outbreaks; validation against DAE/BARI field surveillance logs is the logical next step.

---

## Companion Diagnostic App
Already observing lesions in the field? Use the companion computer vision app to classify Rice & Potato leaf diseases with Grad-CAM and OpenCV lesion severity estimation:
👉 **[Crop Disease Inspector](https://crop-disease-inspector.streamlit.app)** ([GitHub](https://github.com/asikabdullah/rice-potato-disease-severity-app))

## Run Locally
```bash
pip install -r requirements.txt
python -m src.fetch_weather
python -m src.analyze_historical
streamlit run app.py
```
