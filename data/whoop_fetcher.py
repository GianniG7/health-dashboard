from __future__ import annotations
import pandas as pd
from datetime import datetime, timedelta
from typing import Optional

from auth.whoop import WhoopClient
from data.processor import process_hrv
from data.fetcher import (
    _store_df, _store_sleep, _store_daily_stats,
    MODEL_COLUMN_MAP,
)
from db.models import (
    User, HeartRate, HRV, Stress, BodyBattery,
    SleepSession, SleepStage, DailyStats,
)
from db.database import get_session


def _process_whoop_hrv(raw: list[dict]) -> pd.DataFrame:
    if not raw:
        return pd.DataFrame()
    try:
        rows = [{"date": r["date"], "value": r["hrv"]} for r in raw if r.get("date") and r.get("hrv") is not None]
        if not rows:
            return pd.DataFrame()
        df = pd.DataFrame(rows)
        df["date"] = pd.to_datetime(df["date"], errors="coerce").dt.date
        df = df.dropna(subset=["date"])
        df = df.drop_duplicates(subset=["date"])
        df["value"] = pd.to_numeric(df["value"], errors="coerce")
        df = df.dropna(subset=["value"])
        df["value"] = df["value"].astype(float)
        return df
    except Exception as e:
        print(f"_process_whoop_hrv error: {e}")
        return pd.DataFrame()


def _process_whoop_body_battery(raw: list[dict]) -> pd.DataFrame:
    if not raw:
        return pd.DataFrame()
    try:
        rows = [{"date": r["date"], "value": r["recovery_score"]} for r in raw if r.get("date") and r.get("recovery_score") is not None]
        if not rows:
            return pd.DataFrame()
        df = pd.DataFrame(rows)
        df["value"] = pd.to_numeric(df["value"], errors="coerce")
        df = df.dropna(subset=["value"])
        df["value"] = df["value"].astype(int)
        return df
    except Exception as e:
        print(f"_process_whoop_body_battery error: {e}")
        return pd.DataFrame()


def _process_whoop_sleep(raw: list[dict]) -> tuple[pd.DataFrame, pd.DataFrame]:
    if not raw:
        return pd.DataFrame(), pd.DataFrame()
    try:
        rows = []
        stage_rows = []
        seen = set()
        for session in raw:
            if not isinstance(session, dict):
                continue
            session_id = session.get("id")
            if not session_id or session_id in seen:
                continue
            seen.add(session_id)
            start_str = session.get("start")
            end_str = session.get("end")
            if not start_str:
                continue
            try:
                sleep_date = datetime.fromisoformat(start_str).date()
            except (ValueError, TypeError):
                continue
            duration = session.get("duration") or session.get("sleep_duration") or 0
            score = session.get("score") or (session.get("score_state", {}) or {}).get("value")
            rows.append({
                "date": sleep_date,
                "sleep_start": start_str,
                "sleep_end": end_str,
                "duration_seconds": int(duration) if duration else 0,
                "sleep_score": score,
            })
            stages = session.get("stages") or session.get("sleep_stages") or []
            if isinstance(stages, list):
                for stage in stages:
                    if not isinstance(stage, dict):
                        continue
                    stype = stage.get("type") or stage.get("stage") or ""
                    sdur = stage.get("duration") or stage.get("seconds") or 0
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
        print(f"_process_whoop_sleep error: {e}")
        return pd.DataFrame(), pd.DataFrame()


def _process_whoop_activity(raw_recovery: list[dict], raw_cycles: list[dict]) -> pd.DataFrame:
    if not raw_cycles and not raw_recovery:
        return pd.DataFrame()
    try:
        cycles_by_date = {}
        for c in raw_cycles:
            d = c.get("date")
            if d:
                cycles_by_date[d] = c
        rows = []
        for r in raw_recovery:
            day = r.get("date")
            if not day:
                continue
            try:
                parsed_date = datetime.strptime(day, "%Y-%m-%d").date()
            except (ValueError, TypeError):
                continue
            resting_hr = r.get("resting_hr")
            cycle = cycles_by_date.get(day, {})
            calories = cycle.get("kilojoules")
            if calories is not None:
                calories = float(calories) * 0.239006  # kJ to kcal
            rows.append({
                "date": parsed_date,
                "steps": 0,
                "calories": calories if calories else 0.0,
                "resting_hr": int(resting_hr) if resting_hr else None,
                "vo2_max": None,
            })
        for day, c in cycles_by_date.items():
            if any(r["date"] == day for r in rows if isinstance(r.get("date"), datetime)):
                continue
            try:
                parsed_date = datetime.strptime(day, "%Y-%m-%d").date()
            except (ValueError, TypeError):
                continue
            calories = c.get("kilojoules")
            if calories is not None:
                calories = float(calories) * 0.239006
            rows.append({
                "date": parsed_date,
                "steps": 0,
                "calories": calories if calories else 0.0,
                "resting_hr": None,
                "vo2_max": None,
            })
        df = pd.DataFrame(rows)
        if not df.empty:
            df = df.drop_duplicates(subset=["date"])
        return df
    except Exception as e:
        print(f"_process_whoop_activity error: {e}")
        return pd.DataFrame()


def _store_body_battery(session, user_id, df):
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


def fetch_and_store_all(user: User, password: str, days_back: int = 14) -> dict:
    client = WhoopClient(user.whoop_email, password)
    if not client.login():
        raise ConnectionError("Failed to login to Whoop")

    end_date = datetime.now()
    start_date = end_date - timedelta(days=days_back)
    session = get_session()

    client._log(f"\nFetching {days_back} days of Whoop data ({start_date.date()} to {end_date.date()})")

    hr_df = hrv_df = stress_df = bb_df = pd.DataFrame()
    sleep_df = stages_df = stats_df = pd.DataFrame()

    client._log("\n--- Recovery (HRV + Body Battery) ---")
    raw_recovery = []
    try:
        raw_recovery = client.fetch_recovery(start_date, end_date)
        hrv_raw = [r for r in raw_recovery if r.get("hrv") is not None]
        df = _process_whoop_hrv(hrv_raw)
        hrv_df = _store_df(session, user.id, df, HRV)
        client._log(f"  Stored {len(hrv_df)} HRV records")

        bb_raw = [r for r in raw_recovery if r.get("recovery_score") is not None]
        bb_df_raw = _process_whoop_body_battery(bb_raw)
        bb_df = _store_body_battery(session, user.id, bb_df_raw)
        client._log(f"  Stored {len(bb_df)} recovery (body battery) records")
    except Exception as e:
        session.rollback()
        client._log(f"  Recovery failed: {e}")

    client._log("\n--- Sleep ---")
    try:
        raw = client.fetch_sleep(start_date, end_date)
        sdf, stdf = _process_whoop_sleep(raw)
        sleep_df, stages_df = _store_sleep(session, user.id, sdf, stdf)
        client._log(f"  Stored {len(sleep_df)} sleep sessions, {len(stages_df)} stage records")
    except Exception as e:
        session.rollback()
        client._log(f"  Sleep failed: {e}")

    client._log("\n--- Cycles (Daily Activity) ---")
    try:
        raw_cycles = client.fetch_cycles(start_date, end_date)
        df = _process_whoop_activity(raw_recovery, raw_cycles)
        stats_df = _store_daily_stats(session, user.id, df)
        client._log(f"  Stored {len(stats_df)} daily stat records")
    except Exception as e:
        session.rollback()
        client._log(f"  Cycles failed: {e}")

    hr_df = pd.DataFrame()
    stress_df = pd.DataFrame()
    client._log("\n--- Heart Rate & Stress ---")
    client._log("  (not available from Whoop)")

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
