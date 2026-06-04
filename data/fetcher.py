import pandas as pd
from datetime import datetime, timedelta
from typing import Optional

from auth.garmin import GarminClient
from data.processor import (
    process_heart_rates, process_hrv, process_stress,
    process_body_battery, process_sleep, process_daily_stats,
)
from db.models import (
    User, HeartRate, HRV, Stress, BodyBattery,
    SleepSession, SleepStage, DailyStats,
)
from db.database import get_session


MODEL_COLUMN_MAP = {
    HeartRate: ("timestamp", "value"),
    HRV: ("date", "value"),
    Stress: ("timestamp", "value"),
    BodyBattery: ("timestamp", "value"),
}


def _store_df(session, user_id, df, model_cls, col_map=None):
    if df.empty:
        return df
    if col_map is None:
        col_map = MODEL_COLUMN_MAP.get(model_cls, ("timestamp", "value"))
    col_a, col_b = col_map
    session.query(model_cls).filter(model_cls.user_id == user_id).delete()
    mappings = []
    for _, row in df.iterrows():
        try:
            mappings.append({
                "user_id": user_id,
                col_a: row.get(col_a),
                col_b: row.get(col_b),
            })
        except Exception:
            continue
    if mappings:
        session.bulk_insert_mappings(model_cls, mappings)
    session.commit()
    return df


def _store_sleep(session, user_id, df, stages_df):
    if df.empty:
        return df, stages_df
    sub = session.query(SleepStage.id).join(SleepSession).filter(SleepSession.user_id == user_id).subquery()
    session.query(SleepStage).filter(SleepStage.id.in_(sub)).delete(synchronize_session="fetch")
    session.query(SleepSession).filter(SleepSession.user_id == user_id).delete()
    session_mappings = []
    for _, row in df.iterrows():
        try:
            ss = row.get("sleep_start")
            se = row.get("sleep_end")
            session_mappings.append({
                "user_id": user_id,
                "date": row.get("date"),
                "sleep_start": (
                    datetime.fromtimestamp(ss / 1000)
                    if pd.notna(ss) and ss
                    else None
                ),
                "sleep_end": (
                    datetime.fromtimestamp(se / 1000)
                    if pd.notna(se) and se
                    else None
                ),
                "duration_seconds": int(row.get("duration_seconds", 0) or 0),
                "sleep_score": (
                    int(row.get("sleep_score"))
                    if pd.notna(row.get("sleep_score")) and row.get("sleep_score") is not None
                    else None
                ),
            })
        except Exception:
            continue
    if session_mappings:
        session.bulk_insert_mappings(SleepSession, session_mappings)
    session.flush()
    db_sessions = session.query(SleepSession).filter(
        SleepSession.user_id == user_id,
        SleepSession.date.in_([m["date"] for m in session_mappings if m.get("date")]),
    ).all()
    date_to_db_id = {s.date: s.id for s in db_sessions}
    stage_mappings = []
    for _, row in df.iterrows():
        date_val = row.get("date")
        db_id = date_to_db_id.get(date_val)
        if db_id is None:
            continue
        if not stages_df.empty and "date" in stages_df.columns:
            stage_rows = stages_df[stages_df["date"] == date_val]
            for _, srow in stage_rows.iterrows():
                stage_mappings.append({
                    "session_id": db_id,
                    "stage_type": srow.get("stage_type", ""),
                    "duration_seconds": int(srow.get("duration_seconds", 0) or 0),
                })
    if stage_mappings:
        session.bulk_insert_mappings(SleepStage, stage_mappings)
    session.commit()
    return df, stages_df


def _store_daily_stats(session, user_id, df):
    if df.empty:
        return df
    session.query(DailyStats).filter(DailyStats.user_id == user_id).delete()
    mappings = []
    for _, row in df.iterrows():
        try:
            mappings.append({
                "user_id": user_id,
                "date": row.get("date"),
                "steps": int(row.get("steps", 0) or 0),
                "calories": float(row.get("calories", 0) or 0),
                "resting_hr": (
                    int(row.get("resting_hr"))
                    if pd.notna(row.get("resting_hr")) and row.get("resting_hr") is not None
                    else None
                ),
                "vo2_max": (
                    float(row.get("vo2_max"))
                    if pd.notna(row.get("vo2_max")) and row.get("vo2_max") is not None
                    else None
                ),
            })
        except Exception:
            continue
    if mappings:
        session.bulk_insert_mappings(DailyStats, mappings)
    session.commit()
    return df


def fetch_and_store_all(user: User, credential: str, days_back: int = 14, client: Optional[GarminClient] = None) -> dict:
    source = getattr(user, "data_source", "garmin") or "garmin"

    if source == "oura":
        from data.oura_fetcher import fetch_and_store_all as oura_fetch
        return oura_fetch(user, credential, days_back)

    if source == "whoop":
        from data.whoop_fetcher import fetch_and_store_all as whoop_fetch
        return whoop_fetch(user, credential, days_back)

    if client is None:
        client = GarminClient(user.garmin_email, credential)
        if not client.login():
            raise ConnectionError("Failed to login to Garmin Connect")

    end_date = datetime.now()
    start_date = end_date - timedelta(days=days_back)
    session = get_session()

    client._log(f"\nFetching {days_back} days of data ({start_date.date()} to {end_date.date()})")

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
        df = process_hrv(raw)
        hrv_df = _store_df(session, user.id, df, HRV)
        client._log(f"  Stored {len(hrv_df)} HRV records")
    except Exception as e:
        session.rollback()
        client._log(f"  HRV failed: {e}")

    client._log("\n--- Stress ---")
    try:
        raw = client.fetch_stress(start_date, end_date)
        df = process_stress(raw)
        stress_df = _store_df(session, user.id, df, Stress)
        client._log(f"  Stored {len(stress_df)} stress records")
    except Exception as e:
        session.rollback()
        client._log(f"  Stress failed: {e}")

    client._log("\n--- Body Battery ---")
    try:
        raw = client.fetch_body_battery(start_date, end_date)
        df = process_body_battery(raw)
        bb_df = _store_df(session, user.id, df, BodyBattery)
        client._log(f"  Stored {len(bb_df)} body battery records")
    except Exception as e:
        session.rollback()
        client._log(f"  Body Battery failed: {e}")

    client._log("\n--- Sleep ---")
    try:
        raw = client.fetch_sleep(start_date, end_date)
        sdf, stdf = process_sleep(raw)
        sleep_df, stages_df = _store_sleep(session, user.id, sdf, stdf)
        client._log(f"  Stored {len(sleep_df)} sleep sessions, {len(stages_df)} stage records")
    except Exception as e:
        session.rollback()
        client._log(f"  Sleep failed: {e}")

    client._log("\n--- Daily Stats ---")
    try:
        raw = client.fetch_daily_stats(start_date, end_date)
        df = process_daily_stats(raw)
        stats_df = _store_daily_stats(session, user.id, df)
        client._log(f"  Stored {len(stats_df)} daily stat records")
    except Exception as e:
        session.rollback()
        client._log(f"  Daily stats failed: {e}")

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


def load_from_db(user_id: int) -> dict:
    session = get_session()
    try:
        hr_df = pd.read_sql(
            session.query(HeartRate).filter(HeartRate.user_id == user_id).statement,
            session.bind,
        )
        hrv_df = pd.read_sql(
            session.query(HRV).filter(HRV.user_id == user_id).statement,
            session.bind,
        )
        stress_df = pd.read_sql(
            session.query(Stress).filter(Stress.user_id == user_id).statement,
            session.bind,
        )
        bb_df = pd.read_sql(
            session.query(BodyBattery).filter(BodyBattery.user_id == user_id).statement,
            session.bind,
        )
        sleep_df = pd.read_sql(
            session.query(SleepSession).filter(SleepSession.user_id == user_id).statement,
            session.bind,
        )
        stages_df = pd.read_sql(
            session.query(SleepStage)
            .join(SleepSession)
            .filter(SleepSession.user_id == user_id)
            .statement,
            session.bind,
        )
        stats_df = pd.read_sql(
            session.query(DailyStats).filter(DailyStats.user_id == user_id).statement,
            session.bind,
        )
        return {
            "heart_rate": hr_df,
            "hrv": hrv_df,
            "stress": stress_df,
            "body_battery": bb_df,
            "sleep": sleep_df,
            "sleep_stages": stages_df,
            "daily_stats": stats_df,
        }
    finally:
        session.close()
