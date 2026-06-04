from __future__ import annotations
import numpy as np
import pandas as pd


def trends_text(metric_name: str, wow_change: float | None, mom_change: float | None) -> str:
    parts = []
    if wow_change is not None:
        direction = "up" if wow_change > 0 else "down"
        parts.append(f"{abs(wow_change):.0f}% {direction} vs last week")
    if mom_change is not None:
        direction = "up" if mom_change > 0 else "down"
        parts.append(f"{abs(mom_change):.0f}% {direction} vs last month")
    if not parts:
        return f"{metric_name}: insufficient data for trend comparison."
    return f"{metric_name}: " + " | ".join(parts)


def score_interp(score: float | None, label: str) -> str:
    if score is None:
        return f"No {label.lower()} data available yet."
    if score >= 85:
        return f"Your {label} Score is **{score:.0f}** — Excellent! You're in great shape."
    elif score >= 70:
        return f"Your {label} Score is **{score:.0f}** — Good. Solid baseline."
    elif score >= 50:
        return f"Your {label} Score is **{score:.0f}** — Fair. Some room for improvement."
    else:
        return f"Your {label} Score is **{score:.0f}** — Needs attention. Consider rest and recovery."


def hrv_insight(hrv_value: float | None, hrv_trend: float | None) -> str:
    if hrv_value is None:
        return "No HRV data available. HRV is a key recovery metric."
    if hrv_trend is not None and hrv_trend > 0:
        return f"HRV is trending up ({hrv_trend:+.0f}%) — your nervous system is adapting well."
    elif hrv_trend is not None and hrv_trend < 0:
        return f"HRV is trending down ({hrv_trend:+.0f}%) — consider reducing training load."
    return f"Current HRV: {hrv_value:.0f} ms. Stable trend."


def sleep_insight(sleep_score: float | None, duration_h: float, deep_pct: float, rem_pct: float) -> str:
    if sleep_score is None:
        return "No sleep data yet. Wear your device to bed."
    tips = []
    if duration_h < 6:
        tips.append("Try to get at least 7 hours of sleep.")
    if deep_pct < 15:
        tips.append("Deep sleep is low — limit alcohol and caffeine before bed.")
    if rem_pct < 20:
        tips.append("REM sleep is low — consistent sleep timing helps REM cycles.")
    if not tips:
        return f"Sleep looks balanced ({duration_h:.1f}h). Great consistency."
    return " ".join(tips)


def readiness_advice(readiness_score: float | None) -> str:
    if readiness_score is None:
        return "Keep tracking your data to get readiness insights."
    if readiness_score >= 80:
        return "High readiness — great day for a workout or challenging task."
    elif readiness_score >= 60:
        return "Moderate readiness — a moderate workout is fine, but listen to your body."
    else:
        return "Low readiness — prioritize recovery, light movement, and sleep tonight."


def generate_insights(data: dict) -> list[dict]:
    insights = []

    hrv_df = data.get("hrv", pd.DataFrame())
    stress_df = data.get("stress", pd.DataFrame())
    sleep_df = data.get("sleep", pd.DataFrame())
    bb_df = data.get("body_battery", pd.DataFrame())
    daily_df = data.get("daily_stats", pd.DataFrame())

    if not hrv_df.empty and "value" in hrv_df.columns:
        latest = hrv_df["value"].iloc[-1]
        avg = hrv_df["value"].tail(7).mean()
        if latest < avg * 0.85:
            insights.append({
                "type": "warning",
                "icon": "⚠",
                "alt": "Warning: ",
                "title": "HRV Drop Detected",
                "text": f"Your latest HRV ({latest:.0f} ms) is significantly below your 7-day average ({avg:.0f} ms). This may indicate accumulated fatigue or stress.",
            })
        elif latest > avg * 1.15:
            insights.append({
                "type": "positive",
                "icon": "✓",
                "alt": "Positive: ",
                "title": "HRV Improvement",
                "text": f"Your latest HRV ({latest:.0f} ms) is above your 7-day average ({avg:.0f} ms). Your recovery capacity is improving.",
            })

    if not sleep_df.empty:
        latest_sleep = sleep_df.iloc[-1]
        dur = latest_sleep.get("duration_seconds", 0) / 3600
        score = latest_sleep.get("sleep_score")
        if dur < 6:
            insights.append({
                "type": "warning",
                "icon": "\u263D",
                "alt": "Sleep: ",
                "title": "Low Sleep Duration",
                "text": f"You slept only {dur:.1f}h last night. Aim for 7-9 hours for optimal recovery.",
            })
        elif score and score < 60:
            insights.append({
                "type": "warning",
                "icon": "\u263D",
                "alt": "Sleep: ",
                "title": "Poor Sleep Quality",
                "text": f"Your sleep score was {score}. Consider a consistent bedtime routine and reducing screen time before bed.",
            })
        elif dur >= 7 and score and score >= 80:
            insights.append({
                "type": "positive",
                "icon": "\u2605",
                "alt": "Great: ",
                "title": "Great Sleep",
                "text": f"Excellent recovery! {dur:.1f}h of sleep with a score of {score}. Your body is recovering well.",
            })

    if not bb_df.empty:
        last_24 = bb_df.tail(24)
        if not last_24.empty and "value" in last_24.columns:
            min_bb = last_24["value"].min()
            max_bb = last_24["value"].max()
            recharge = max_bb - min_bb
            current_bb = last_24["value"].iloc[-1]
            if current_bb < 25:
                insights.append({
                    "type": "warning",
                    "icon": "\u26A1",
                    "alt": "Battery: ",
                    "title": "Low Body Battery",
                    "text": f"Your body battery is critically low ({current_bb:.0f}). Prioritize rest and recovery today.",
                })
            if recharge < 30:
                insights.append({
                    "type": "info",
                    "icon": "\u26A1",
                    "alt": "Battery: ",
                    "title": "Low Overnight Recharge",
                    "text": f"Your body battery only recharged {recharge:.0f} points overnight. Poor sleep quality may be affecting recovery.",
                })

    if not stress_df.empty and "value" in stress_df.columns:
        avg_stress_7d = stress_df["value"].tail(7 * 24).mean()
        if avg_stress_7d > 60:
            insights.append({
                "type": "warning",
                "icon": "\u26A0",
                "alt": "Warning: ",
                "title": "Elevated Stress Levels",
                "text": f"Your 7-day average stress is {avg_stress_7d:.0f}/100. Consider incorporating stress-reduction practices like meditation or light exercise.",
            })
        elif avg_stress_7d < 30:
            insights.append({
                "type": "positive",
                "icon": "\u2714",
                "alt": "Good: ",
                "title": "Low Stress Levels",
                "text": f"Your 7-day average stress is {avg_stress_7d:.0f}/100. You're managing stress well — keep it up!",
            })

    if not daily_df.empty and "steps" in daily_df.columns:
        avg_steps = daily_df["steps"].tail(7).mean()
        if avg_steps < 5000:
            insights.append({
                "type": "info",
                "icon": "\uD83D\uDC63",
                "alt": "Steps: ",
                "title": "Low Activity",
                "text": f"You're averaging {avg_steps:.0f} steps per day. Try to reach at least 7,500 steps for better health outcomes.",
            })
        elif avg_steps > 10000:
            insights.append({
                "type": "positive",
                "icon": "\uD83D\uDC63",
                "alt": "Steps: ",
                "title": "Great Activity Level",
                "text": f"You're averaging {avg_steps:.0f} steps per day. Excellent consistency!",
            })

    if not insights:
        insights.append({
            "type": "info",
            "icon": "\uD83D\uDCA1",
            "alt": "Tip: ",
            "title": "Not Enough Data",
            "text": "Keep syncing your Garmin device. More data will unlock personalized insights and anomaly detection.",
        })

    return insights


def detect_anomalies(data: dict) -> list[dict]:
    anomalies = []
    hrv_df = data.get("hrv", pd.DataFrame())
    sleep_df = data.get("sleep", pd.DataFrame())

    if len(hrv_df) >= 14 and "value" in hrv_df.columns:
        vals = hrv_df["value"].values
        mean = np.mean(vals)
        std = np.std(vals)
        latest = vals[-1]
        if std > 0 and abs(latest - mean) > 2 * std:
            direction = "elevated" if latest > mean else "reduced"
            anomalies.append({
                "metric": "HRV",
                "value": f"{latest:.0f} ms",
                "expected": f"{mean:.0f} ± {std:.0f} ms",
                "direction": direction,
            })

    if len(sleep_df) >= 14 and "duration_seconds" in sleep_df.columns:
        vals = sleep_df["duration_seconds"].values / 3600
        mean = np.mean(vals)
        std = np.std(vals)
        latest = vals[-1]
        if std > 0 and abs(latest - mean) > 2 * std:
            direction = "more" if latest > mean else "less"
            anomalies.append({
                "metric": "Sleep Duration",
                "value": f"{latest:.1f}h",
                "expected": f"{mean:.1f} ± {std:.1f}h",
                "direction": direction,
            })

    return anomalies
