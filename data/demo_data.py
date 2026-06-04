import pandas as pd
import numpy as np
from datetime import datetime, timedelta, date


def generate_demo_data(days: int = 30) -> dict:
    end_date = datetime.now()
    start_date = end_date - timedelta(days=days)

    dates = [start_date + timedelta(days=i) for i in range(days)]
    date_strs = [d.strftime("%Y-%m-%d") for d in dates]

    np.random.seed(42)

    hr_vals = []
    for d in dates:
        base = 60 + 10 * np.sin(d.timestamp() / 86400 * 0.1)
        for _ in range(24):
            hr = base + np.random.normal(0, 8)
            hr_vals.append({"timestamp": d.replace(hour=_, minute=0), "value": max(40, min(180, int(hr)))})
    hr_df = pd.DataFrame(hr_vals)

    hrv_base = 50 + 5 * np.sin(np.arange(days) * 0.3) + np.random.normal(0, 5, days)
    hrv_df = pd.DataFrame({"date": date_strs, "value": np.clip(hrv_base, 20, 120)})

    stress_vals = []
    for d in dates:
        base = 40 + 10 * np.sin(d.timestamp() / 86400 * 0.15)
        for _ in range(24):
            s = base + np.random.normal(0, 15)
            stress_vals.append({"timestamp": d.replace(hour=_, minute=0), "value": max(0, min(100, int(s)))})
    stress_df = pd.DataFrame(stress_vals)

    bb_vals = []
    for d in dates:
        t = d.timestamp() / 86400
        for h in range(24):
            cycle = 50 + 30 * np.sin((h - 6) / 24 * np.pi) + 10 * np.sin(t * 0.05)
            bb_vals.append({"timestamp": d.replace(hour=h, minute=0), "value": max(5, min(100, int(cycle + np.random.normal(0, 5))))})
    bb_df = pd.DataFrame(bb_vals)

    sleep_sessions = []
    sleep_stages = []
    for i, d in enumerate(dates):
        dur = 7 + np.random.normal(0, 0.8) + 0.5 * np.sin(i * 0.5)
        dur_sec = int(max(4.5, min(10, dur)) * 3600)
        score = 65 + 10 * np.sin(i * 0.4) + np.random.normal(0, 5)
        score = max(30, min(100, int(score)))
        light = int(dur_sec * (0.45 + np.random.normal(0, 0.05)))
        deep = int(dur_sec * (0.20 + np.random.normal(0, 0.04)))
        rem = int(dur_sec * (0.25 + np.random.normal(0, 0.04)))
        total = light + deep + rem
        if total > 0:
            light = int(light / total * dur_sec)
            deep = int(deep / total * dur_sec)
            rem = dur_sec - light - deep

        sleep_start = d.replace(hour=23, minute=0) + timedelta(minutes=int(np.random.uniform(-30, 60)))
        sleep_end = sleep_start + timedelta(seconds=dur_sec)

        sleep_sessions.append({
            "date": d,
            "sleep_start": int(sleep_start.timestamp() * 1000),
            "sleep_end": int(sleep_end.timestamp() * 1000),
            "duration_seconds": dur_sec,
            "sleep_score": score,
        })
        sleep_stages.extend([
            {"date": d, "stage_type": "light", "duration_seconds": light},
            {"date": d, "stage_type": "deep", "duration_seconds": deep},
            {"date": d, "stage_type": "rem", "duration_seconds": rem},
        ])
    sleep_df = pd.DataFrame(sleep_sessions)
    stages_df = pd.DataFrame(sleep_stages)

    steps_base = 7000 + 2000 * np.sin(np.arange(days) * 0.5) + np.random.normal(0, 1500, days)
    vo2_base = 42 + 5 * np.sin(np.arange(days) * 0.2) + np.random.normal(0, 2, days)
    stats_df = pd.DataFrame({
        "date": dates,
        "steps": np.clip(steps_base, 1000, 25000).astype(int),
        "calories": 2000 + np.random.normal(0, 200, days),
        "resting_hr": np.clip(58 + 3 * np.sin(np.arange(days) * 0.2) + np.random.normal(0, 2, days), 45, 80).astype(int),
        "vo2_max": np.clip(vo2_base, 25, 60).round(1),
    })

    return {
        "heart_rate": hr_df,
        "hrv": hrv_df,
        "stress": stress_df,
        "body_battery": bb_df,
        "sleep": sleep_df,
        "sleep_stages": stages_df,
        "daily_stats": stats_df,
    }
