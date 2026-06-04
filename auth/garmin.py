from __future__ import annotations
import json
from pathlib import Path
from datetime import datetime, timedelta

from cryptography.fernet import Fernet
from garminconnect import Garmin

from config import DATA_DIR, ENCRYPTION_KEY_FILE


def _get_cipher():
    if ENCRYPTION_KEY_FILE.exists():
        key = ENCRYPTION_KEY_FILE.read_bytes()
    else:
        key = Fernet.generate_key()
        ENCRYPTION_KEY_FILE.write_bytes(key)
        ENCRYPTION_KEY_FILE.chmod(0o600)
    return Fernet(key)


def encrypt_password(password: str) -> str:
    cipher = _get_cipher()
    return cipher.encrypt(password.encode()).decode()


def decrypt_password(encrypted: str) -> str:
    cipher = _get_cipher()
    return cipher.decrypt(encrypted.encode()).decode()


def _safe_get(data, *keys):
    for key in keys:
        if isinstance(data, dict):
            val = data.get(key)
            if val is not None:
                return val
        elif isinstance(data, list) and key == "all":
            return data
    return None


def _extract_ts_pairs(data, possible_keys=None):
    results = []
    if not data:
        return results
    if not possible_keys:
        possible_keys = []

    if isinstance(data, dict):
        for key in possible_keys + list(data.keys()):
            val = data.get(key)
            if isinstance(val, list) and len(val) > 0:
                for item in val:
                    if isinstance(item, list) and len(item) >= 2:
                        ts, v = item[0], item[1]
                        if v is not None:
                            results.append({"timestamp": ts, "value": v})
                    elif isinstance(item, dict):
                        ts = item.get("timestamp") or item.get("date") or item.get("calendarDate")
                        v = item.get("value") or item.get("val") or item.get("bodyBatteryValue")
                        if ts is not None and v is not None:
                            results.append({"timestamp": ts, "value": v})
                if results:
                    return results

        for key in list(data.keys()):
            val = data.get(key)
            if isinstance(val, list) and key not in ("date", "calendarDate", "sleepStages"):
                for item in val:
                    if isinstance(item, dict):
                        ts = item.get("timestamp") or item.get("date") or item.get("calendarDate")
                        v = item.get("value") or item.get("val")
                        if ts is not None and v is not None:
                            results.append({"timestamp": ts, "value": v})

    return results


class GarminClient:
    def __init__(self, email: str, password: str):
        self.email = email
        self._password = password
        self.client: Garmin | None = None
        self.debug_log: list[str] = []
        self.last_error: str = ""
        self.mfa_required: bool = False

    def _log(self, msg: str):
        self.debug_log.append(msg)
        print(msg)

    def login(self, mfa_code: str = "") -> bool:
        try:
            if mfa_code:
                self.client = Garmin(self.email, self._password, prompt_mfa=lambda: mfa_code)
            else:
                self.client = Garmin(self.email, self._password)

            self._apply_timeout(self.client)

            self.client.login()
            self._log(f"Garmin login successful for {self.email}")
            self.last_error = ""
            self.mfa_required = False
            return True
        except Exception as e:
            msg = str(e)
            self._log(f"Garmin login failed: {msg}")
            self.last_error = msg
            self.mfa_required = "mfa" in msg.lower() or "two-factor" in msg.lower() or "2fa" in msg.lower() or "one-time code" in msg.lower()
            return False

    def _apply_timeout(self, gc: Garmin, timeout: int = 10):
        try:
            garth_client = getattr(gc, "garth", None)
            if garth_client is None:
                return
            garth_client.configure(timeout=timeout, retries=0)
            self._log(f"  Applied timeout={timeout}s, retries=0 to garth client")
        except Exception as e:
            self._log(f"  Could not apply timeout: {e}")

    def fetch_heart_rates(self, start_date: datetime, end_date: datetime) -> list[dict]:
        if not self.client:
            return []
        data = []
        current = start_date
        while current <= end_date:
            day_str = current.strftime("%Y-%m-%d")
            try:
                day_data = self.client.get_heart_rates(day_str)
                if not day_data:
                    continue
                extracted = _extract_ts_pairs(day_data, ["heartRateValues", "hrValues", "values"])
                if extracted:
                    self._log(f"  HR {day_str}: {len(extracted)} values")
                    data.extend(extracted)
                else:
                    self._log(f"  HR {day_str}: unexpected format keys={list(day_data.keys()) if isinstance(day_data, dict) else type(day_data).__name__}")
            except Exception as e:
                self._log(f"  HR {day_str}: error - {e}")
            current += timedelta(days=1)
        return data

    def fetch_hrv(self, start_date: datetime, end_date: datetime) -> list[dict]:
        if not self.client:
            return []
        data = []
        current = start_date
        while current <= end_date:
            day_str = current.strftime("%Y-%m-%d")
            try:
                day_data = self.client.get_hrv_data(day_str)
                if not day_data:
                    continue

                found = False
                if isinstance(day_data, dict):
                    summary = day_data.get("hrvSummary") or day_data
                    if isinstance(summary, dict):
                        hrv_vals = summary.get("hrvValues") or summary.get("values")
                        if isinstance(hrv_vals, list):
                            for entry in hrv_vals:
                                if isinstance(entry, dict):
                                    val = entry.get("value") or entry.get("lastNightAvg")
                                    if val is not None:
                                        d = entry.get("calendarDate", day_str)
                                        data.append({"date": d, "value": val})
                                        found = True
                        if not found:
                            last_night = summary.get("lastNightAvg") or summary.get("weeklyAvg")
                            if last_night is not None:
                                data.append({"date": day_str, "value": last_night})
                                found = True
                if found:
                    self._log(f"  HRV {day_str}: {data[-1]['value']}")
                else:
                    self._log(f"  HRV {day_str}: no data found keys={list(day_data.keys()) if isinstance(day_data, dict) else type(day_data).__name__}")
            except Exception as e:
                self._log(f"  HRV {day_str}: error - {e}")
            current += timedelta(days=1)
        return data

    def fetch_stress(self, start_date: datetime, end_date: datetime) -> list[dict]:
        if not self.client:
            return []
        data = []
        current = start_date
        while current <= end_date:
            day_str = current.strftime("%Y-%m-%d")
            try:
                day_data = self.client.get_stress_data(day_str)
                if not day_data:
                    continue
                extracted = _extract_ts_pairs(day_data, ["stressValues", "values", "stress"])
                if extracted:
                    self._log(f"  Stress {day_str}: {len(extracted)} values")
                    data.extend(extracted)
                else:
                    self._log(f"  Stress {day_str}: unexpected format keys={list(day_data.keys()) if isinstance(day_data, dict) else type(day_data).__name__}")
            except Exception as e:
                self._log(f"  Stress {day_str}: error - {e}")
            current += timedelta(days=1)
        return data

    def fetch_body_battery(self, start_date: datetime, end_date: datetime) -> list[dict]:
        if not self.client:
            return []
        try:
            raw = self.client.get_body_battery(
                start_date.strftime("%Y-%m-%d"),
                end_date.strftime("%Y-%m-%d"),
            )
            if not raw:
                return []
            data = []
            if isinstance(raw, list):
                for day_entry in raw:
                    if not isinstance(day_entry, dict):
                        continue
                    bb_vals = day_entry.get("bodyBatteryValues") or day_entry.get("values") or day_entry.get("bodyBatteryValuesArray")
                    if isinstance(bb_vals, list):
                        for entry in bb_vals:
                            if isinstance(entry, list) and len(entry) >= 2:
                                ts, val = entry[0], entry[1]
                                if val is not None:
                                    data.append({"timestamp": ts, "value": val})
                            elif isinstance(entry, dict):
                                ts = entry.get("timestamp") or entry.get("date") or entry.get("calendarDate")
                                val = entry.get("value") or entry.get("bodyBatteryValue") or entry.get("bodyBatteryStatus")
                                if ts is not None and val is not None:
                                    data.append({"timestamp": ts, "value": val})
            if data:
                self._log(f"  Body Battery: {len(data)} total values across {len(raw)} days")
            else:
                self._log(f"  Body Battery: no values extracted (raw format: {type(raw).__name__})")
            return data
        except Exception as e:
            self._log(f"  Body Battery: error - {e}")
            return []

    def fetch_sleep(self, start_date: datetime, end_date: datetime) -> list[dict]:
        if not self.client:
            return []
        data = []
        current = start_date
        while current <= end_date:
            day_str = current.strftime("%Y-%m-%d")
            try:
                sleep_data = self.client.get_sleep_data(day_str)
                if sleep_data and isinstance(sleep_data, dict):
                    daily = sleep_data.get("dailySleepDTO")
                    if daily and daily.get("sleepTimeSeconds", 0) > 0:
                        data.append(sleep_data)
                        self._log(f"  Sleep {day_str}: {daily.get('sleepTimeSeconds', 0)}s, score={daily.get('sleepScores', {}).get('overall', {}).get('value', 'N/A')}")
                    else:
                        self._log(f"  Sleep {day_str}: no sleep data")
                else:
                    self._log(f"  Sleep {day_str}: empty response")
            except Exception as e:
                self._log(f"  Sleep {day_str}: error - {e}")
            current += timedelta(days=1)
        return data

    def fetch_daily_stats(self, start_date: datetime, end_date: datetime) -> list[dict]:
        if not self.client:
            return []
        data = []
        current = start_date
        while current <= end_date:
            day_str = current.strftime("%Y-%m-%d")
            try:
                stats = self.client.get_stats(day_str)
                if stats and isinstance(stats, dict) and stats.get("privacyProtected") is not True:
                    steps = stats.get("steps", 0) or 0
                    self._log(f"  Stats {day_str}: {steps} steps, HR={stats.get('restingHeartRate', 'N/A')}")
                    data.append(stats)
                else:
                    self._log(f"  Stats {day_str}: no data")
            except Exception as e:
                self._log(f"  Stats {day_str}: error - {e}")
            current += timedelta(days=1)
        return data
