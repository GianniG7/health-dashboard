from __future__ import annotations
import pandas as pd
import numpy as np


def rolling_avg(df: pd.DataFrame, col: str, window: int = 7) -> pd.Series:
    if col not in df.columns or df.empty:
        return pd.Series(dtype=float)
    return df[col].rolling(window=window, min_periods=1).mean()


def _period_over_period(df: pd.DataFrame, col: str, window: int, required_min: int) -> tuple[float | None, float | None]:
    if col not in df.columns or len(df) < required_min:
        return None, None
    last = df[col].tail(window).mean()
    prev = df[col].tail(window * 2).head(window).mean()
    if pd.isna(prev) or prev == 0:
        return None, None
    delta = ((last - prev) / prev) * 100
    return delta, last - prev


def week_over_week(df: pd.DataFrame, col: str) -> tuple[float | None, float | None]:
    return _period_over_period(df, col, window=7, required_min=14)


def month_over_month(df: pd.DataFrame, col: str) -> tuple[float | None, float | None]:
    return _period_over_period(df, col, window=30, required_min=60)


def baseline_vs_current(df: pd.DataFrame, col: str, baseline_days: int = 30) -> tuple[float | None, float | None]:
    if col not in df.columns or len(df) < baseline_days:
        return None, None
    current = df[col].tail(7).mean()
    baseline = df[col].tail(baseline_days + 7).head(baseline_days).mean()
    if pd.isna(baseline) or baseline == 0:
        return None, None
    delta = ((current - baseline) / baseline) * 100
    return delta, current - baseline


def day_comparison(df: pd.DataFrame, col: str, label_col: str = "date") -> pd.DataFrame:
    if df.empty or col not in df.columns:
        return pd.DataFrame()
    copy = df.copy()
    if "dow" not in copy.columns:
        if label_col in copy.columns:
            copy["dow"] = pd.to_datetime(copy[label_col]).dt.dayofweek
        elif "timestamp" in copy.columns:
            copy["dow"] = pd.to_datetime(copy["timestamp"]).dt.dayofweek
    dow_map = {0: "Mon", 1: "Tue", 2: "Wed", 3: "Thu", 4: "Fri", 5: "Sat", 6: "Sun"}
    copy["day_name"] = copy["dow"].map(dow_map)
    return copy.groupby("day_name")[col].agg(["mean", "std", "min", "max"]).reindex(
        ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    )


def trend_direction(series: pd.Series) -> str:
    if len(series) < 3:
        return "stable"
    x = np.arange(len(series))
    slope, _ = np.polyfit(x, series.dropna().values[:len(x)], 1)
    if slope > 0.05:
        return "improving"
    elif slope < -0.05:
        return "declining"
    return "stable"
