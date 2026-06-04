# Vitalis — Health Dashboard (Streamlit + Garmin)

## Project Overview
Personal health dashboard that connects to Garmin Connect, visualizes fitness/wellness metrics, and provides analytics. Built with Streamlit.

## Tech Stack
- **Framework**: Streamlit >=1.28 (single-page app with session-state routing)
- **Data**: pandas, numpy, scipy, statsmodels (Holt-Winters forecasting)
- **Visualization**: Plotly >=5.17
- **Database**: SQLAlchemy 2.0 + SQLite (WAL mode)
- **Auth**: Garmin Connect API (`garminconnect` lib), passwords encrypted via `cryptography.fernet.Fernet`
- **Testing**: pytest (no mocking lib, uses demo data fixtures)

## Project Structure
- `app.py` — Main entry point (Streamlit page config, CSS, routing)
- `config.py` — Colors, paths, Plotly template, env vars (`GARMIN_EMAIL`, `GARMIN_PASSWORD`)
- `analytics/` — insights, predictions (forecasting), scores (0-100 composites), trends
- `auth/` — GarminClient wrapper with encrypted password storage
- `data/` — fetcher, processor (timestamp parsing, outlier capping), demo_data generator
- `db/` — SQLAlchemy models (User, HeartRate, HRV, Stress, BodyBattery, SleepSession, SleepStage, DailyStats)
- `ui/` — Streamlit page components (login, dashboard, sleep, hrv_stress, trends, predictions, profile)
- `utils/` — cache (TTL decorator), helpers (date formatting), theme (Plotly dark/light)
- `tests/` — pytest with conftest fixtures for sample DataFrames
- `data_storage/` — Runtime SQLite DB + Fernet encryption key (gitignored)

## Commands
- **Run app**: `streamlit run app.py`
- **Install deps**: `pip install -r requirements.txt`
- **Run tests**: `python -m pytest tests/ -v`
- **Run all tests (including slow)**: `python -m pytest tests/ -v --runslow`

## Coding Conventions
- Python 3.10+ with `from __future__ import annotations`
- Type hints preferred but not enforced
- Snake_case for functions/vars, PascalCase for classes, ALL_CAPS for constants
- Relative imports within packages (`from auth.garmin import GarminClient`)
- No linter/formatter config yet

## Security & Privacy
- Garmin credentials encrypted with Fernet (key stored in `data_storage/.encryption_key`)
- SQLite DB stores health metrics locally only
- No data sent to external services beyond Garmin Connect API
- Demo mode uses synthetic data (no real credentials needed)
- Never commit `.env`, `data_storage/`, or `.encryption_key`
- Session state in Streamlit is client-side only
