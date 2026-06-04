from __future__ import annotations
import pandas as pd
import numpy as np
from datetime import datetime


def _to_timestamp(ts):
    if ts is None:
        return None
    if isinstance(ts, datetime):
        return ts
    if isinstance(ts, (int, float)):
        try:
            if ts > 1e12:
                return datetime.fromtimestamp(ts / 1000)
            return datetime.fromtimestamp(ts)
        except (OSError, ValueError, OverflowError):
            return None
    if isinstance(ts, str):
        try:
            return datetime.fromisoformat(ts)
        except (ValueError, TypeError):
            try:
                return datetime.strptime(ts, "%Y-%m-%dT%H:%M:%S.%f")
            except (ValueError, TypeError):
                try:
                    return datetime.strptime(ts, "%Y-%m-%d %H:%M:%S")
                except (ValueError, TypeError):
                    return None
    try:
        return pd.to_datetime(ts)
    except Exception:
        return None


def _process_ts_df(raw: list[dict], name: str, min_val: float | None = None, dtype: type = int) -> pd.DataFrame:
    if not raw:
        return pd.DataFrame()
    try:
        df = pd.DataFrame(raw)
        if "timestamp" not in df.columns or "value" not in df.columns:
            return pd.DataFrame()
        df["timestamp"] = df["timestamp"].apply(_to_timestamp)
        df = df.dropna(subset=["timestamp"])
        df = df.sort_values("timestamp").drop_duplicates(subset=["timestamp"])
        df["value"] = pd.to_numeric(df["value"], errors="coerce")
        df = df.dropna(subset=["value"])
        if min_val is not None:
            df = df[df["value"] >= min_val]
        df["value"] = df["value"].astype(dtype)
        return df
    except Exception as e:
        print(f"{name} error: {e}")
        return pd.DataFrame()


def process_heart_rates(raw: list[dict]) -> pd.DataFrame:
    return _process_ts_df(raw, "process_heart_rates")


def process_hrv(raw: list[dict]) -> pd.DataFrame:
    if not raw:
        return pd.DataFrame()
    try:
        df = pd.DataFrame(raw)
        if "date" not in df.columns or "value" not in df.columns:
            return pd.DataFrame()
        df["date"] = pd.to_datetime(df["date"], errors="coerce").dt.date
        df = df.dropna(subset=["date"])
        df = df.drop_duplicates(subset=["date"])
        df["value"] = pd.to_numeric(df["value"], errors="coerce")
        df = df.dropna(subset=["value"])
        df["value"] = df["value"].astype(float)
        return df
    except Exception as e:
        print(f"process_hrv error: {e}")
        return pd.DataFrame()


def process_stress(raw: list[dict]) -> pd.DataFrame:
    return _process_ts_df(raw, "process_stress", min_val=0.0)


def process_body_battery(raw: list[dict]) -> pd.DataFrame:
    return _process_ts_df(raw, "process_body_battery")


def process_sleep(raw_sessions: list[dict]) -> tuple[pd.DataFrame, pd.DataFrame]:
    if not raw_sessions:
        return pd.DataFrame(), pd.DataFrame()
    try:
        rows = []
        stage_rows = []
        seen = set()
        for session in raw_sessions:
            if not isinstance(session, dict):
                continue
            daily_sleep = session.get("dailySleepDTO", {})
            if not daily_sleep:
                continue
            sleep_date_str = daily_sleep.get("calendarDate")
            if not sleep_date_str:
                continue
            if sleep_date_str in seen:
                continue
            seen.add(sleep_date_str)
            try:
                sleep_date = datetime.strptime(sleep_date_str, "%Y-%m-%d").date()
            except (ValueError, TypeError):
                continue
            dur = daily_sleep.get("sleepTimeSeconds", 0) or 0
            score = None
            sleep_scores = daily_sleep.get("sleepScores", {})
            if sleep_scores:
                overall = sleep_scores.get("overall", {}) or sleep_scores.get("sleepQuality", {})
                if overall:
                    score = overall.get("value") or overall.get("score")
            rows.append({
                "date": sleep_date,
                "sleep_start": daily_sleep.get("sleepStartTimestampLocal") or daily_sleep.get("sleepStartTimestampGMT"),
                "sleep_end": daily_sleep.get("sleepEndTimestampLocal") or daily_sleep.get("sleepEndTimestampGMT"),
                "duration_seconds": dur,
                "sleep_score": score,
            })
            stages = daily_sleep.get("sleepMovement", [])
            if not stages:
                stages = session.get("sleepStages", [])
            if not stages:
                stages = daily_sleep.get("sleepStage", [])
            if not stages:
                stages = daily_sleep.get("sleepLevels", [])
            for stage in (stages or []):
                if not isinstance(stage, dict):
                    continue
                stage_type = (
                    stage.get("activity", "")
                    or stage.get("stageType", "")
                    or stage.get("sleepStage", "")
                    or stage.get("type", "")
                )
                duration_raw = stage.get("duration", "")
                if isinstance(duration_raw, str):
                    duration_raw = duration_raw.replace("PT", "").replace("S", "")
                try:
                    stage_dur = int(duration_raw)
                except (ValueError, TypeError):
                    stage_dur = stage.get("seconds", 0) or stage.get("durationInSeconds", 0) or 0
                try:
                    stage_dur = int(stage_dur)
                except (ValueError, TypeError):
                    stage_dur = 0
                if stage_dur > 0 and stage_type:
                    stage_rows.append({
                        "date": sleep_date,
                        "stage_type": stage_type.lower(),
                        "duration_seconds": stage_dur,
                    })
        sessions_df = pd.DataFrame(rows)
        stages_df = pd.DataFrame(stage_rows)
        return sessions_df, stages_df
    except Exception as e:
        print(f"process_sleep error: {e}")
        return pd.DataFrame(), pd.DataFrame()


def process_daily_stats(raw: list[dict]) -> pd.DataFrame:
    if not raw:
        return pd.DataFrame()
    try:
        rows = []
        for stat in raw:
            date_str = stat.get("calendarDate")
            if not date_str:
                continue
            try:
                parsed_date = datetime.strptime(date_str, "%Y-%m-%d").date()
            except (ValueError, TypeError):
                continue
            steps = stat.get("steps") or stat.get("stepCount") or stat.get("totalSteps")
            if steps is None:
                steps = 0
            calories = stat.get("totalKilocalories") or stat.get("calories") or stat.get("activeKilocalories")
            if calories is None:
                calories = 0
            resting_hr = stat.get("restingHeartRate") or stat.get("restingHr")
            vo2_max = stat.get("vo2Max") or stat.get("vo2MaxValue") or stat.get("maxV02") or stat.get("vO2Max")
            rows.append({
                "date": parsed_date,
                "steps": int(steps) if steps else 0,
                "calories": float(calories) if calories else 0.0,
                "resting_hr": int(resting_hr) if resting_hr else None,
                "vo2_max": float(vo2_max) if vo2_max else None,
            })
        df = pd.DataFrame(rows)
        if not df.empty:
            df = df.drop_duplicates(subset=["date"])
        return df
    except Exception as e:
        print(f"process_daily_stats error: {e}")
        return pd.DataFrame()


def cap_outliers(df: pd.DataFrame, col: str, n_std: float = 3.5) -> pd.DataFrame:
    if col not in df.columns or df[col].empty:
        return df
    vals = df[col].dropna()
    if len(vals) < 4:
        return df
    from scipy import stats as scipy_stats
    z = np.abs(scipy_stats.zscore(vals))
    if any(z > n_std):
        upper = vals[z < n_std].max() if any(z < n_std) else vals.max()
        lower = vals[z < n_std].min() if any(z < n_std) else vals.min()
        df[col] = df[col].clip(lower, upper)
    return df


def resample_data(df: pd.DataFrame, value_col: str, rule: str = "1D") -> pd.DataFrame:
    if df.empty or "timestamp" not in df.columns:
        return df
    df = df.set_index("timestamp")
    resampled = df[value_col].resample(rule).mean().reset_index()
    resampled.columns = ["timestamp", value_col]
    return resampled
