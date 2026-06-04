from __future__ import annotations
import pandas as pd
from datetime import datetime, timedelta
from typing import Optional

from auth.oura import OuraClient
from data.processor import (
    process_heart_rates, process_hrv, process_stress,
    process_body_battery, process_sleep, process_daily_stats,
)
from data.fetcher import (
    _store_df, _store_sleep, _store_daily_stats,
    MODEL_COLUMN_MAP,
)
from db.models import (
    User, HeartRate, HRV, Stress, BodyBattery,
    SleepSession, SleepStage, DailyStats,
)
from db.database import get_session


def _process_oura_hrv(raw: list[dict]) -> pd.DataFrame:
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
        print(f"_process_oura_hrv error: {e}")
        return pd.DataFrame()


def _process_oura_readiness(raw: list[dict]) -> pd.DataFrame:
    if not raw:
        return pd.DataFrame()
    try:
        df = pd.DataFrame(raw)
        if "date" not in df.columns or "value" not in df.columns:
            return pd.DataFrame()
        df = df.dropna(subset=["date", "value"])
        df["value"] = pd.to_numeric(df["value"], errors="coerce")
        df = df.dropna(subset=["value"])
        df["value"] = df["value"].astype(int)
        return df
    except Exception as e:
        print(f"_process_oura_readiness error: {e}")
        return pd.DataFrame()


def _process_oura_sleep(raw: list[dict]) -> tuple[pd.DataFrame, pd.DataFrame]:
    if not raw:
        return pd.DataFrame(), pd.DataFrame()
    try:
        rows = []
        stage_rows = []
        seen = set()
        for session in raw:
            if not isinstance(session, dict):
                continue
            day = session.get("day")
            if not day or day in seen:
                continue
            seen.add(day)
            try:
                sleep_date = datetime.strptime(day, "%Y-%m-%d").date()
            except (ValueError, TypeError):
                continue
            score = session.get("score")
            bedtime_start = session.get("bedtime_start")
            bedtime_end = session.get("bedtime_end")
            duration = session.get("total_sleep_duration") or session.get("duration") or 0
            rows.append({
                "date": sleep_date,
                "sleep_start": bedtime_start,
                "sleep_end": bedtime_end,
                "duration_seconds": int(duration),
                "sleep_score": score,
            })
            phases = session.get("sleep_phases") or session.get("sleep_phase_5_min_summary") or session.get("stages")
            if isinstance(phases, list):
                for phase in phases:
                    if not isinstance(phase, dict):
                        continue
                    stype = phase.get("type") or phase.get("stage") or ""
                    sdur = phase.get("duration") or phase.get("seconds") or 0
                    try:
                        sdur = int(sdur)
                    except (ValueError, TypeError):
                        sdur = 0
                    if sdur > 0 and stype:
                        stage_rows.append({
                            "date": sleep_date,
                            "stage_type": stype.lower(),
                            "duration_seconds": sdur,
                        })
        sessions_df = pd.DataFrame(rows)
        stages_df = pd.DataFrame(stage_rows)
        return sessions_df, stages_df
    except Exception as e:
        print(f"_process_oura_sleep error: {e}")
        return pd.DataFrame(), pd.DataFrame()


def _process_oura_activity(raw: list[dict]) -> pd.DataFrame:
    if not raw:
        return pd.DataFrame()
    try:
        rows = []
        for item in raw:
            day = item.get("day")
            if not day:
                continue
            try:
                parsed_date = datetime.strptime(day, "%Y-%m-%d").date()
            except (ValueError, TypeError):
                continue
            steps = item.get("steps", 0) or 0
            calories = item.get("total_burned_calories") or item.get("calories") or item.get("active_calories") or 0
            resting_hr = item.get("resting_heart_rate") or item.get("resting_hr")
            vo2_max = item.get("vo2_max") or item.get("max_vo2")
            rows.append({
                "date": parsed_date,
                "steps": int(steps),
                "calories": float(calories) if calories else 0.0,
                "resting_hr": int(resting_hr) if resting_hr else None,
                "vo2_max": float(vo2_max) if vo2_max else None,
            })
        df = pd.DataFrame(rows)
        if not df.empty:
            df = df.drop_duplicates(subset=["date"])
        return df
    except Exception as e:
        print(f"_process_oura_activity error: {e}")
        return pd.DataFrame()


def _store_readiness(session, user_id, df):
    if df.empty:
        return df
    session.query(BodyBattery).filter(BodyBattery.user_id == user_id).delete()
    mappings = []
    for _, row in df.iterrows():
        try:
            mappings.append({
                "user_id": user_id,
                "timestamp": row.get("date"),
                "value": row.get("value"),
            })
        except Exception:
            continue
    if mappings:
        session.bulk_insert_mappings(BodyBattery, mappings)
    session.commit()
    return df


def fetch_and_store_all(user: User, pat: str, days_back: int = 14) -> dict:
    client = OuraClient(pat)
    if not client.verify():
        raise ConnectionError("Failed to verify Oura Personal Access Token")

    end_date = datetime.now()
    start_date = end_date - timedelta(days=days_back)
    session = get_session()

    client._log(f"\nFetching {days_back} days of Oura data ({start_date.date()} to {end_date.date()})")

    hr_df = hrv_df = stress_df = bb_df = pd.DataFrame()
    sleep_df = stages_df = stats_df = pd.DataFrame()

    client._log("\n--- Heart Rate ---")
    try:
        raw = client.fetch_heart_rates(start_date, end_date)
        df = process_heart_rates(raw)
        hr_df = _store_df(session, user.id, df, HeartRate)
        client._log(f"  Stored {len(hr_df)} HR records")
    except Exception as e:
        session.rollback()
        client._log(f"  HR failed: {e}")

    client._log("\n--- HRV ---")
    try:
        raw = client.fetch_hrv(start_date, end_date)
        df = _process_oura_hrv(raw)
        hrv_df = _store_df(session, user.id, df, HRV)
        client._log(f"  Stored {len(hrv_df)} HRV records")
    except Exception as e:
        session.rollback()
        client._log(f"  HRV failed: {e}")

    client._log("\n--- Readiness (Body Battery) ---")
    try:
        raw = client.fetch_readiness(start_date, end_date)
        df = _process_oura_readiness(raw)
        bb_df = _store_readiness(session, user.id, df)
        client._log(f"  Stored {len(bb_df)} readiness records")
    except Exception as e:
        session.rollback()
        client._log(f"  Readiness failed: {e}")

    client._log("\n--- Sleep ---")
    try:
        raw = client.fetch_sleep(start_date, end_date)
        sdf, stdf = _process_oura_sleep(raw)
        sleep_df, stages_df = _store_sleep(session, user.id, sdf, stdf)
        client._log(f"  Stored {len(sleep_df)} sleep sessions, {len(stages_df)} stage records")
    except Exception as e:
        session.rollback()
        client._log(f"  Sleep failed: {e}")

    client._log("\n--- Daily Activity ---")
    try:
        raw = client.fetch_daily_activity(start_date, end_date)
        df = _process_oura_activity(raw)
        stats_df = _store_daily_stats(session, user.id, df)
        client._log(f"  Stored {len(stats_df)} daily stat records")
    except Exception as e:
        session.rollback()
        client._log(f"  Daily activity failed: {e}")

    stress_df = pd.DataFrame()
    client._log("\n--- Stress ---")
    client._log("  (not available from Oura)")

    client._log(f"\nDone. HR={len(hr_df)} HRV={len(hrv_df)} Stress={len(stress_df)} BB={len(bb_df)} Sleep={len(sleep_df)} Stages={len(stages_df)} Stats={len(stats_df)}")

    session.close()

    return {
        "debug_log": client.debug_log,
        "heart_rate": hr_df,
        "hrv": hrv_df,
        "stress": stress_df,
        "body_battery": bb_df,
        "sleep": sleep_df,
        "sleep_stages": stages_df,
        "daily_stats": stats_df,
    }
