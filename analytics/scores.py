from __future__ import annotations
import pandas as pd
import numpy as np


def compute_sleep_score(duration_hours: float, efficiency: float,
                        light_pct: float, deep_pct: float, rem_pct: float,
                        consistency_7d: float) -> float:
    duration_score = min(100, duration_hours / 9 * 100)
    efficiency_score = min(100, efficiency / 0.95 * 100)
    stage_score = 100 - abs(light_pct - 50) * 0.5 - abs(deep_pct - 20) * 1.5 - abs(rem_pct - 25) * 1.0
    stage_score = max(0, min(100, stage_score))
    consistency_score = max(0, 100 - consistency_7d * 5)
    return round(0.30 * duration_score + 0.25 * efficiency_score + 0.25 * stage_score + 0.20 * consistency_score)


def compute_recovery_score(hrv_trend: float, resting_hr: float,
                           avg_stress: float, body_battery_recharge: float) -> float:
    hrv_score = min(100, max(0, (hrv_trend - 20) / 1.5))
    rhr_score = min(100, max(0, (70 - resting_hr) * 2))
    stress_score = max(0, 100 - avg_stress * 1.2)
    bb_score = min(100, body_battery_recharge * 1.25)
    return round(0.30 * hrv_score + 0.20 * rhr_score + 0.20 * stress_score + 0.30 * bb_score)


def compute_readiness_score(sleep_score: float, recovery_score: float, hrv_trend_norm: float) -> float:
    return round(0.35 * sleep_score + 0.40 * recovery_score + 0.25 * hrv_trend_norm)


def compute_all_scores(sleep_df: pd.DataFrame, hrv_df: pd.DataFrame,
                       stress_df: pd.DataFrame, body_battery_df: pd.DataFrame,
                       daily_df: pd.DataFrame, sleep_stages_df: pd.DataFrame | None = None,
                       lookback_days: int = 7) -> dict:
    scores = {}

    if not sleep_df.empty:
        latest = sleep_df.iloc[-1]
        dur_h = latest.get("duration_seconds", 0) / 3600

        sleep_start = latest.get("sleep_start")
        sleep_end = latest.get("sleep_end")
        if pd.notna(sleep_start) and pd.notna(sleep_end) and sleep_start and sleep_end:
            sleep_dur_sec = (pd.Timestamp(sleep_end) - pd.Timestamp(sleep_start)).total_seconds()
            eff = latest.get("duration_seconds", 0) / sleep_dur_sec if sleep_dur_sec > 0 else 0.85
        else:
            eff = 0.85

        lp = dp = rp = None
        if sleep_stages_df is not None and not sleep_stages_df.empty:
            latest_date = latest.get("date")
            if latest_date is not None:
                stage_rows = sleep_stages_df[sleep_stages_df["date"] == latest_date]
                total_stage_dur = stage_rows["duration_seconds"].sum()
                if total_stage_dur > 0:
                    light = stage_rows[stage_rows["stage_type"] == "light"]["duration_seconds"].sum()
                    deep = stage_rows[stage_rows["stage_type"] == "deep"]["duration_seconds"].sum()
                    rem = stage_rows[stage_rows["stage_type"] == "rem"]["duration_seconds"].sum()
                    lp = (light / total_stage_dur) * 100
                    dp = (deep / total_stage_dur) * 100
                    rp = (rem / total_stage_dur) * 100

        if lp is None:
            lp = 50
        if dp is None:
            dp = 20
        if rp is None:
            rp = 25

        dur_std = sleep_df["duration_seconds"].tail(lookback_days).std() / 3600 if len(sleep_df) >= lookback_days else 0
        scores["sleep"] = compute_sleep_score(dur_h, eff, lp, dp, rp, dur_std)
    else:
        scores["sleep"] = None

    if not hrv_df.empty and not daily_df.empty and not stress_df.empty and not body_battery_df.empty:
        hrv_trend = hrv_df["value"].tail(7).mean() if len(hrv_df) >= 7 else hrv_df["value"].mean()
        rhr = daily_df["resting_hr"].dropna().iloc[-1] if not daily_df.empty and "resting_hr" in daily_df.columns else 65
        avg_stress = stress_df.tail(7 * 24)["value"].mean() if len(stress_df) >= 7 * 24 else stress_df["value"].mean()
        bb = body_battery_df["value"].tail(24)
        bb_recharge = bb.max() - bb.min() if len(bb) > 0 else 50
        scores["recovery"] = compute_recovery_score(hrv_trend, rhr, avg_stress, bb_recharge)
    else:
        scores["recovery"] = None

    if scores.get("sleep") is not None and scores.get("recovery") is not None:
        hrv_norm = min(100, scores["recovery"])
        scores["readiness"] = compute_readiness_score(scores["sleep"], scores["recovery"], hrv_norm)
    else:
        scores["readiness"] = None

    return scores
