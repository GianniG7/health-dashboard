import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import pandas as pd
import numpy as np
import pytest
from datetime import datetime, timedelta, date


@pytest.fixture
def sample_demo_data():
    from data.demo_data import generate_demo_data
    return generate_demo_data(days=30)


@pytest.fixture
def sample_hrv_df():
    dates = pd.date_range(end=datetime.now(), periods=30, freq="D")
    return pd.DataFrame({
        "date": [d.date() for d in dates],
        "value": 50 + 5 * np.sin(np.arange(30) * 0.3) + np.random.normal(0, 5, 30),
    })


@pytest.fixture
def sample_sleep_df():
    dates = [datetime.now().date() - timedelta(days=i) for i in range(14)]
    rows = []
    for i, d in enumerate(dates):
        dur = int((7 + np.random.normal(0, 0.5)) * 3600)
        rows.append({
            "date": d,
            "sleep_start": datetime.combine(d, datetime.min.time()) - timedelta(hours=7),
            "sleep_end": datetime.combine(d, datetime.min.time()),
            "duration_seconds": dur,
            "sleep_score": int(70 + np.random.normal(0, 5)),
        })
    return pd.DataFrame(rows)


@pytest.fixture
def sample_sleep_stages_df():
    dates = [datetime.now().date() - timedelta(days=i) for i in range(14)]
    rows = []
    for d in dates:
        dur = 28800
        rows.append({"date": d, "stage_type": "light", "duration_seconds": int(dur * 0.45)})
        rows.append({"date": d, "stage_type": "deep", "duration_seconds": int(dur * 0.20)})
        rows.append({"date": d, "stage_type": "rem", "duration_seconds": int(dur * 0.25)})
        rows.append({"date": d, "stage_type": "awake", "duration_seconds": int(dur * 0.10)})
    return pd.DataFrame(rows)


@pytest.fixture
def sample_stress_df():
    now = datetime.now()
    timestamps = [now - timedelta(hours=i) for i in range(7 * 24, 0, -1)]
    return pd.DataFrame({
        "timestamp": timestamps,
        "value": np.clip(40 + np.random.normal(0, 15, len(timestamps)), 0, 100).astype(int),
    })


@pytest.fixture
def sample_body_battery_df():
    now = datetime.now()
    timestamps = [now - timedelta(hours=i) for i in range(48, 0, -1)]
    return pd.DataFrame({
        "timestamp": timestamps,
        "value": np.clip(50 + 30 * np.sin(np.linspace(0, 2 * np.pi, len(timestamps))) + np.random.normal(0, 5, len(timestamps)), 5, 100).astype(int),
    })


@pytest.fixture
def sample_daily_stats_df():
    dates = [datetime.now().date() - timedelta(days=i) for i in range(14)]
    return pd.DataFrame({
        "date": dates,
        "steps": np.random.randint(3000, 15000, 14),
        "calories": 2000 + np.random.normal(0, 200, 14),
        "resting_hr": np.random.randint(52, 68, 14),
        "vo2_max": np.round(40 + np.random.normal(0, 3, 14), 1),
    })


@pytest.fixture
def sample_heart_rate_df():
    now = datetime.now()
    timestamps = [now - timedelta(hours=i) for i in range(168, 0, -1)]
    return pd.DataFrame({
        "timestamp": timestamps,
        "value": np.clip(65 + np.random.normal(0, 10, len(timestamps)), 40, 180).astype(int),
    })
