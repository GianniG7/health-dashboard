from __future__ import annotations
import pandas as pd
import numpy as np
from scipy import stats as scipy_stats
from statsmodels.tsa.holtwinters import ExponentialSmoothing


def forecast_simple(series: pd.Series, periods: int = 7) -> np.ndarray | None:
    if len(series.dropna()) < 7:
        return None
    try:
        model = ExponentialSmoothing(
            series.dropna().values,
            seasonal_periods=7,
            trend="add",
            seasonal="add",
            initialization_method="estimated",
        ).fit(optimized=True)
        forecast = model.forecast(periods)
        return np.asarray(forecast)
    except Exception:
        try:
            model = ExponentialSmoothing(
                series.dropna().values,
                trend="add",
                initialization_method="estimated",
            ).fit()
            forecast = model.forecast(periods)
            return np.asarray(forecast)
        except Exception:
            return None


def _compute_ci(series: pd.Series, forecast_values: np.ndarray, alpha: float = 0.05) -> tuple[np.ndarray, np.ndarray]:
    vals = series.dropna().values
    residuals = vals - np.concatenate([[np.nan], vals[:-1]]) if len(vals) > 1 else np.zeros_like(vals)
    residuals = residuals[~np.isnan(residuals)]
    if len(residuals) < 3:
        std = np.std(vals) * 0.2 if len(vals) > 0 else 1.0
    else:
        std = np.std(residuals)
    z = scipy_stats.norm.ppf(1 - alpha / 2)
    h = np.arange(1, len(forecast_values) + 1)
    margin = z * std * np.sqrt(h)
    lower = forecast_values - margin
    upper = forecast_values + margin
    return lower, upper


def forecast_hrv(hrv_df: pd.DataFrame, periods: int = 7) -> tuple | None:
    if hrv_df.empty or "value" not in hrv_df.columns:
        return None
    series = hrv_df.set_index("date")["value"] if "date" in hrv_df.columns else hrv_df["value"]
    forecast = forecast_simple(series, periods)
    if forecast is None:
        return None
    last_date = pd.to_datetime(series.index[-1]) if hasattr(series.index, "dtype") else pd.Timestamp.today()
    pred_dates = pd.date_range(start=last_date + pd.Timedelta(days=1), periods=periods)
    lower, upper = _compute_ci(series, forecast)
    return pred_dates, forecast, lower, upper


def forecast_sleep(sleep_df: pd.DataFrame, periods: int = 7) -> tuple | None:
    if sleep_df.empty or "duration_seconds" not in sleep_df.columns:
        return None
    series = sleep_df.set_index("date")["duration_seconds"] / 3600
    forecast = forecast_simple(series, periods)
    if forecast is None:
        return None
    last_date = pd.to_datetime(series.index[-1])
    pred_dates = pd.date_range(start=last_date + pd.Timedelta(days=1), periods=periods)
    lower, upper = _compute_ci(series, forecast)
    return pred_dates, forecast, lower, upper


def forecast_stress(daily_stress: pd.Series, periods: int = 7) -> tuple | None:
    if len(daily_stress.dropna()) < 7:
        return None
    forecast = forecast_simple(daily_stress, periods)
    if forecast is None:
        return None
    last_date = pd.Timestamp.today()
    pred_dates = pd.date_range(start=last_date + pd.Timedelta(days=1), periods=periods)
    lower, upper = _compute_ci(daily_stress, forecast)
    return pred_dates, forecast, lower, upper


def compute_sickness_risk(data: dict) -> dict:
    """
    Compute sickness risk (0-100) by comparing last 7 days to prior 7 days
    across key biomarkers. Returns dict with risk_score, risk_level, factors, recommendations.
    """
    hrv_df = data.get("hrv", pd.DataFrame())
    daily_df = data.get("daily_stats", pd.DataFrame())
    sleep_df = data.get("sleep", pd.DataFrame())
    stress_df = data.get("stress", pd.DataFrame())
    body_battery_df = data.get("body_battery", pd.DataFrame())

    factors = []

    # 1. HRV Decline (30%) — strongest early indicator
    if not hrv_df.empty and "value" in hrv_df.columns and len(hrv_df) >= 14:
        vals = hrv_df["value"].values
        recent = vals[-7:].mean()
        baseline = vals[-14:-7].mean()
        if baseline > 0:
            drop_pct = max(0, (baseline - recent) / baseline * 100)
            score = min(100, drop_pct * 2.5)
            factors.append({"name": "HRV Decline", "score": round(score), "weight": 30,
                            "detail": f"{recent:.0f} ms (baseline {baseline:.0f} ms)"})

    # 2. Resting HR Rise (25%) — increases when fighting infection
    if not daily_df.empty and "resting_hr" in daily_df.columns and len(daily_df) >= 14:
        vals = daily_df["resting_hr"].values
        recent = vals[-7:].mean()
        baseline = vals[-14:-7].mean()
        if baseline > 0:
            increase = max(0, recent - baseline)
            score = min(100, increase * 10)
            factors.append({"name": "Resting HR Rise", "score": round(score), "weight": 25,
                            "detail": f"{recent:.0f} bpm (baseline {baseline:.0f} bpm)"})

    # 3. Sleep Disruption (20%)
    sleep_score = 0
    sleep_detail = ""
    if not sleep_df.empty and "duration_seconds" in sleep_df.columns and len(sleep_df) >= 14:
        hours = sleep_df["duration_seconds"].values / 3600
        recent_s = hours[-7:].mean()
        base_s = hours[-14:-7].mean()
        if base_s > 0:
            dur_score = min(100, max(0, (base_s - recent_s) / base_s * 100 * 3))
            sleep_score = dur_score
        if "sleep_score" in sleep_df.columns:
            sq = sleep_df["sleep_score"].values
            recent_sq = sq[-7:].mean()
            base_sq = sq[-14:-7].mean()
            if base_sq > 0:
                q_score = min(100, max(0, (base_sq - recent_sq) / base_sq * 100 * 2))
                sleep_score = max(sleep_score, q_score)
        sleep_detail = f"{recent_s:.1f}h (baseline {base_s:.1f}h)"
    if sleep_score > 0:
        factors.append({"name": "Sleep Disruption", "score": round(sleep_score), "weight": 20,
                        "detail": sleep_detail})

    # 4. Stress Increase (15%)
    if not stress_df.empty and "value" in stress_df.columns:
        daily_s = stress_df.set_index("timestamp")["value"].resample("D").mean()
        if len(daily_s) >= 14:
            recent = daily_s[-7:].mean()
            baseline = daily_s[-14:-7].mean()
            if baseline > 0:
                inc_pct = max(0, (recent - baseline) / baseline * 100)
                score = min(100, inc_pct * 1.5)
                factors.append({"name": "Stress Increase", "score": round(score), "weight": 15,
                                "detail": f"{recent:.0f} (baseline {baseline:.0f})"})

    # 5. Body Battery Recharge Drop (10%)
    if not body_battery_df.empty and "value" in body_battery_df.columns:
        bb = body_battery_df.set_index("timestamp")["value"].resample("D").agg(["min", "max"])
        bb["recharge"] = bb["max"] - bb["min"]
        if len(bb) >= 14:
            recent = bb["recharge"][-7:].mean()
            baseline = bb["recharge"][-14:-7].mean()
            if baseline > 0:
                drop = max(0, (baseline - recent) / baseline * 100)
                score = min(100, drop * 2)
                factors.append({"name": "Battery Recharge Drop", "score": round(score), "weight": 10,
                                "detail": f"{recent:.0f} (baseline {baseline:.0f})"})

    total_weight = sum(f["weight"] for f in factors)
    if total_weight == 0:
        return {"risk_score": 0, "risk_level": "unknown", "factors": [],
                "recommendations": ["Not enough data. Keep tracking HRV, resting heart rate, and sleep."]}

    risk_score = sum(f["score"] * f["weight"] for f in factors) / total_weight

    if risk_score < 20:
        risk_level = "low"
        recommendations = [
            "Your biomarkers look normal. Maintain good sleep, nutrition, and exercise habits.",
        ]
    elif risk_score < 40:
        risk_level = "moderate"
        recommendations = [
            "Early signals detected. Prioritize sleep, hydration, and consider reducing training intensity.",
        ]
    elif risk_score < 65:
        risk_level = "elevated"
        recommendations = [
            "Your body may be fighting something. Rest up, stay hydrated, and monitor for symptoms.",
        ]
    else:
        risk_level = "high"
        recommendations = [
            "Strong immune activation signals. Take a rest day and consult a healthcare provider if symptoms develop.",
        ]

    top = max(factors, key=lambda f: f["score"] * f["weight"])
    recommendations.append(f"Key signal: {top['name']} ({top['detail']}). Watch for additional symptoms over the next 24-48 hours.")

    return {"risk_score": round(risk_score), "risk_level": risk_level, "factors": factors,
            "recommendations": recommendations}


def _daily_risk_series(data: dict) -> pd.Series | None:
    """Compute a day-by-day sickness risk time series for forecasting."""
    hrv_df = data.get("hrv", pd.DataFrame())
    daily_df = data.get("daily_stats", pd.DataFrame())
    sleep_df = data.get("sleep", pd.DataFrame())

    # Build aligned date index from available data
    dates = set()
    if not hrv_df.empty and "date" in hrv_df.columns:
        dates.update(pd.to_datetime(hrv_df["date"]).dt.date.astype(str))
    if not daily_df.empty and "date" in daily_df.columns:
        dates.update(pd.to_datetime(daily_df["date"]).dt.date.astype(str))
    if not sleep_df.empty and "date" in sleep_df.columns:
        dates.update(pd.to_datetime(sleep_df["date"]).dt.date.astype(str))
    dates = sorted(dates)
    if len(dates) < 14:
        return None

    risk_by_date = {}
    for d in dates:
        dt = pd.to_datetime(d)
        end = dt
        start = end - pd.Timedelta(days=13)
        recent_end = end
        recent_start = end - pd.Timedelta(days=6)
        base_end = recent_start - pd.Timedelta(days=1)
        base_start = start

        scores = []
        weights = []

        # HRV factor
        if not hrv_df.empty and "date" in hrv_df.columns and "value" in hrv_df.columns:
            hrv = hrv_df.copy()
            hrv["date"] = pd.to_datetime(hrv["date"])
            recent_h = hrv[(hrv["date"] >= recent_start) & (hrv["date"] <= recent_end)]["value"].mean()
            base_h = hrv[(hrv["date"] >= base_start) & (hrv["date"] <= base_end)]["value"].mean()
            if base_h and base_h > 0 and not pd.isna(recent_h) and not pd.isna(base_h):
                drop = max(0, (base_h - recent_h) / base_h * 100)
                scores.append(min(100, drop * 2.5))
                weights.append(30)

        # Resting HR factor
        if not daily_df.empty and "date" in daily_df.columns and "resting_hr" in daily_df.columns:
            ddf = daily_df.copy()
            ddf["date"] = pd.to_datetime(ddf["date"])
            recent_r = ddf[(ddf["date"] >= recent_start) & (ddf["date"] <= recent_end)]["resting_hr"].mean()
            base_r = ddf[(ddf["date"] >= base_start) & (ddf["date"] <= base_end)]["resting_hr"].mean()
            if base_r and base_r > 0 and not pd.isna(recent_r) and not pd.isna(base_r):
                inc = max(0, recent_r - base_r)
                scores.append(min(100, inc * 10))
                weights.append(25)

        if scores and sum(weights) > 0:
            risk_by_date[d] = sum(s * w for s, w in zip(scores, weights)) / sum(weights)
        else:
            risk_by_date[d] = None

    series = pd.Series({k: v for k, v in risk_by_date.items() if v is not None})
    return series if len(series) >= 7 else None


def forecast_sickness_risk(data: dict, periods: int = 7) -> tuple | None:
    """Forecast sickness risk score 7 days ahead."""
    series = _daily_risk_series(data)
    if series is None:
        return None
    forecast = forecast_simple(series, periods)
    if forecast is None:
        return None
    last_date = pd.to_datetime(series.index[-1])
    pred_dates = pd.date_range(start=last_date + pd.Timedelta(days=1), periods=periods)
    lower, upper = _compute_ci(series, forecast)
    return pred_dates, forecast, lower, upper, series


def forecast_readiness(sleep_scores: pd.Series, recovery_scores: pd.Series, hrv_scores: pd.Series | None = None, periods: int = 7) -> tuple | None:
    if len(sleep_scores.dropna()) < 7 or len(recovery_scores.dropna()) < 7:
        return None
    if hrv_scores is not None and len(hrv_scores.dropna()) >= 7:
        readiness = sleep_scores * 0.35 + recovery_scores * 0.40 + hrv_scores * 0.25
    else:
        readiness = sleep_scores * 0.35 + recovery_scores * 0.65
    forecast = forecast_simple(readiness, periods)
    if forecast is None:
        return None
    last_date = pd.Timestamp.today()
    pred_dates = pd.date_range(start=last_date + pd.Timedelta(days=1), periods=periods)
    lower, upper = _compute_ci(readiness, forecast)
    return pred_dates, forecast, lower, upper
