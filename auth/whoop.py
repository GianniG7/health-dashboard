from __future__ import annotations
import requests
from datetime import datetime, timedelta
from typing import Optional

from config import WHOOP_CLIENT_ID, WHOOP_CLIENT_SECRET


WHOOP_AUTH_URL = "https://api.prod.whoop.com/oauth/oauth/token"
WHOOP_API_BASE = "https://api.prod.whoop.com"


class WhoopClient:
    def __init__(self, email: str, password: str):
        self.email = email
        self._password = password
        self._session = requests.Session()
        self._token: Optional[str] = None
        self.debug_log: list[str] = []

    def _log(self, msg: str):
        self.debug_log.append(msg)
        print(msg)

    def login(self) -> bool:
        try:
            resp = requests.post(WHOOP_AUTH_URL, data={
                "grant_type": "password",
                "username": self.email,
                "password": self._password,
                "client_id": WHOOP_CLIENT_ID,
                "client_secret": WHOOP_CLIENT_SECRET,
            })
            if resp.status_code != 200:
                self._log(f"Whoop login failed: {resp.status_code} {resp.text[:200]}")
                return False
            body = resp.json()
            self._token = body.get("access_token")
            if not self._token:
                self._log("Whoop login: no access_token in response")
                return False
            self._session.headers.update({"Authorization": f"Bearer {self._token}"})
            self._log(f"Whoop login successful for {self.email}")
            return True
        except Exception as e:
            self._log(f"Whoop login error: {e}")
            return False

    def _get(self, path: str, params: Optional[dict] = None) -> dict:
        if not self._token:
            raise PermissionError("Not authenticated")
        url = f"{WHOOP_API_BASE}/{path.lstrip('/')}"
        resp = self._session.get(url, params=params)
        if resp.status_code == 401:
            raise PermissionError("Whoop token expired")
        resp.raise_for_status()
        return resp.json()

    def fetch_recovery(self, start_date: datetime, end_date: datetime) -> list[dict]:
        try:
            data = self._get("v4/recovery", {
                "start": start_date.strftime("%Y-%m-%dT00:00:00Z"),
                "end": end_date.strftime("%Y-%m-%dT23:59:59Z"),
            })
            items = data.get("records", [])
            self._log(f"  Recovery: {len(items)} records")
            results = []
            for item in items:
                score = item.get("score", {}) or {}
                day = item.get("created_at", "")[:10]
                hrv = score.get("hrv_baseline") or score.get("hrv")
                resting_hr = score.get("resting_heart_rate_baseline") or score.get("resting_heart_rate")
                recovery_score = score.get("recovery_score")
                results.append({
                    "date": day,
                    "hrv": hrv,
                    "resting_hr": resting_hr,
                    "recovery_score": recovery_score,
                })
            return results
        except Exception as e:
            self._log(f"  Recovery error: {e}")
            return []

    def fetch_sleep(self, start_date: datetime, end_date: datetime) -> list[dict]:
        try:
            data = self._get("v4/sleep", {
                "start": start_date.strftime("%Y-%m-%dT00:00:00Z"),
                "end": end_date.strftime("%Y-%m-%dT23:59:59Z"),
            })
            items = data.get("records", [])
            self._log(f"  Sleep: {len(items)} sessions")
            return items
        except Exception as e:
            self._log(f"  Sleep error: {e}")
            return []

    def fetch_cycles(self, start_date: datetime, end_date: datetime) -> list[dict]:
        try:
            data = self._get("v4/cycle", {
                "start": start_date.strftime("%Y-%m-%dT00:00:00Z"),
                "end": end_date.strftime("%Y-%m-%dT23:59:59Z"),
            })
            items = data.get("records", [])
            self._log(f"  Cycles: {len(items)} records")
            results = []
            for item in items:
                score = item.get("score", {}) or {}
                day = item.get("created_at", "")[:10]
                strain = score.get("strain")
                kilojoules = score.get("kilojoules")
                avg_hr = score.get("average_heart_rate")
                results.append({
                    "date": day,
                    "strain": strain,
                    "kilojoules": kilojoules,
                    "avg_heart_rate": avg_hr,
                })
            return results
        except Exception as e:
            self._log(f"  Cycles error: {e}")
            return []
