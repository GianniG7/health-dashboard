from __future__ import annotations
import requests
from datetime import datetime, timedelta
from typing import Optional


OURA_API_BASE = "https://api.ouraring.com/v2/api"


class OuraClient:
    def __init__(self, pat: str):
        self.pat = pat
        self._session = requests.Session()
        self._session.headers.update({"Authorization": f"Bearer {pat}"})
        self.debug_log: list[str] = []

    def _log(self, msg: str):
        self.debug_log.append(msg)
        print(msg)

    def _get(self, path: str, params: Optional[dict] = None) -> dict:
        url = f"{OURA_API_BASE}/{path.lstrip('/')}"
        resp = self._session.get(url, params=params)
        if resp.status_code == 401:
            raise PermissionError("Invalid Oura Personal Access Token")
        resp.raise_for_status()
        return resp.json()

    def verify(self) -> bool:
        try:
            self._get("personal_info")
            return True
        except Exception:
            return False

    def fetch_heart_rates(self, start_date: datetime, end_date: datetime) -> list[dict]:
        try:
            data = self._get("heartrate", {
                "start_date": start_date.strftime("%Y-%m-%d"),
                "end_date": end_date.strftime("%Y-%m-%d"),
            })
            items = data.get("data", [])
            self._log(f"  HR: {len(items)} values")
            return [
                {"timestamp": item["timestamp"], "value": item["value"]}
                for item in items if item.get("value") is not None
            ]
        except Exception as e:
            self._log(f"  HR error: {e}")
            return []

    def fetch_hrv(self, start_date: datetime, end_date: datetime) -> list[dict]:
        try:
            data = self._get("daily_hrv", {
                "start_date": start_date.strftime("%Y-%m-%d"),
                "end_date": end_date.strftime("%Y-%m-%d"),
            })
            items = data.get("data", [])
            self._log(f"  HRV: {len(items)} days")
            return [
                {"date": item["day"], "value": item["hrv_rmssd_milli"]}
                for item in items
                if item.get("day") and item.get("hrv_rmssd_milli") is not None
            ]
        except Exception as e:
            self._log(f"  HRV error: {e}")
            return []

    def fetch_readiness(self, start_date: datetime, end_date: datetime) -> list[dict]:
        try:
            data = self._get("daily_readiness", {
                "start_date": start_date.strftime("%Y-%m-%d"),
                "end_date": end_date.strftime("%Y-%m-%d"),
            })
            items = data.get("data", [])
            self._log(f"  Readiness: {len(items)} days")
            return [
                {"date": item["day"], "value": item["score"]}
                for item in items
                if item.get("day") and item.get("score") is not None
            ]
        except Exception as e:
            self._log(f"  Readiness error: {e}")
            return []

    def fetch_sleep(self, start_date: datetime, end_date: datetime) -> list[dict]:
        try:
            data = self._get("sleep", {
                "start_date": start_date.strftime("%Y-%m-%d"),
                "end_date": end_date.strftime("%Y-%m-%d"),
            })
            items = data.get("data", [])
            self._log(f"  Sleep: {len(items)} sessions")
            return items
        except Exception as e:
            self._log(f"  Sleep error: {e}")
            return []

    def fetch_daily_activity(self, start_date: datetime, end_date: datetime) -> list[dict]:
        try:
            data = self._get("daily_activity", {
                "start_date": start_date.strftime("%Y-%m-%d"),
                "end_date": end_date.strftime("%Y-%m-%d"),
            })
            items = data.get("data", [])
            self._log(f"  Activity: {len(items)} days")
            return items
        except Exception as e:
            self._log(f"  Activity error: {e}")
            return []
