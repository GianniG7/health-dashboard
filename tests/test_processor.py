import pandas as pd
import numpy as np
from datetime import datetime

from data.processor import (
    _to_timestamp, process_heart_rates, process_hrv, process_stress,
    process_body_battery, process_sleep, process_daily_stats,
    cap_outliers, resample_data,
)


class TestToTimestamp:
    def test_none(self):
        assert _to_timestamp(None) is None

    def test_datetime_passthrough(self):
        dt = datetime(2024, 1, 15, 10, 30)
        assert _to_timestamp(dt) is dt

    def test_unix_seconds(self):
        result = _to_timestamp(1705312200)
        assert isinstance(result, datetime)
        assert result.year == 2024

    def test_unix_milliseconds(self):
        result = _to_timestamp(1705312200000)
        assert isinstance(result, datetime)
        assert result.year == 2024

    def test_iso_string(self):
        result = _to_timestamp("2024-01-15T10:30:00")
        assert isinstance(result, datetime)
        assert result.hour == 10

    def test_iso_string_no_t(self):
        result = _to_timestamp("2024-01-15 10:30:00")
        assert isinstance(result, datetime)
        assert result.hour == 10

    def test_invalid_string_returns_none(self):
        assert _to_timestamp("not-a-date") is None


class TestProcessHeartRates:
    def test_empty_input(self):
        result = process_heart_rates([])
        assert result.empty

    def test_basic_processing(self):
        raw = [
            {"timestamp": 1705312200, "value": 72},
            {"timestamp": 1705315800, "value": 85},
        ]
        result = process_heart_rates(raw)
        assert not result.empty
        assert len(result) == 2
        assert result["value"].dtype == int

    def test_duplicate_timestamps(self):
        raw = [
            {"timestamp": 1705312200, "value": 72},
            {"timestamp": 1705312200, "value": 75},
        ]
        result = process_heart_rates(raw)
        assert len(result) == 1

    def test_missing_columns(self):
        raw = [{"foo": 1, "bar": 2}]
        result = process_heart_rates(raw)
        assert result.empty

    def test_negative_values_pass(self):
        raw = [{"timestamp": 1705312200, "value": -5}]
        result = process_heart_rates(raw)
        assert not result.empty
        assert result["value"].iloc[0] == -5


class TestProcessHRV:
    def test_empty_input(self):
        result = process_hrv([])
        assert result.empty

    def test_basic_processing(self):
        raw = [{"date": "2024-01-15", "value": 65.2}]
        result = process_hrv(raw)
        assert not result.empty
        assert result["value"].dtype == float

    def test_duplicate_dates(self):
        raw = [
            {"date": "2024-01-15", "value": 65.2},
            {"date": "2024-01-15", "value": 68.0},
        ]
        result = process_hrv(raw)
        assert len(result) == 1


class TestProcessStress:
    def test_empty_input(self):
        result = process_stress([])
        assert result.empty

    def test_negative_values_filtered(self):
        raw = [
            {"timestamp": 1705312200, "value": 45},
            {"timestamp": 1705315800, "value": -10},
            {"timestamp": 1705319400, "value": 60},
        ]
        result = process_stress(raw)
        assert len(result) == 2
        assert (result["value"] >= 0).all()


class TestProcessBodyBattery:
    def test_empty_input(self):
        result = process_body_battery([])
        assert result.empty

    def test_basic_processing(self):
        raw = [{"timestamp": 1705312200, "value": 75}]
        result = process_body_battery(raw)
        assert not result.empty
        assert result["value"].iloc[0] == 75


class TestProcessSleep:
    def test_empty_input(self):
        sessions, stages = process_sleep([])
        assert sessions.empty
        assert stages.empty

    def test_valid_session(self):
        raw = [{
            "dailySleepDTO": {
                "calendarDate": "2024-01-15",
                "sleepTimeSeconds": 28800,
                "sleepStartTimestampLocal": 1705276800000,
                "sleepEndTimestampLocal": 1705305600000,
                "sleepScores": {"overall": {"value": 82}},
            }
        }]
        sessions, stages = process_sleep(raw)
        assert not sessions.empty
        assert sessions["duration_seconds"].iloc[0] == 28800
        assert sessions["sleep_score"].iloc[0] == 82

    def test_missing_sleep_data(self):
        raw = [{"dailySleepDTO": {"calendarDate": "2024-01-15", "sleepTimeSeconds": 0}}]
        sessions, stages = process_sleep(raw)
        assert not sessions.empty
        assert sessions["duration_seconds"].iloc[0] == 0

    def test_with_stages(self):
        raw = [{
            "dailySleepDTO": {
                "calendarDate": "2024-01-15",
                "sleepTimeSeconds": 28800,
                "sleepStartTimestampLocal": 1705276800000,
                "sleepEndTimestampLocal": 1705305600000,
                "sleepMovement": [
                    {"activity": "light", "duration": "PT3600S"},
                    {"activity": "deep", "duration": "PT1800S"},
                ],
            }
        }]
        sessions, stages = process_sleep(raw)
        assert not stages.empty
        assert len(stages) == 2


class TestProcessDailyStats:
    def test_empty_input(self):
        result = process_daily_stats([])
        assert result.empty

    def test_full_record(self):
        raw = [{
            "calendarDate": "2024-01-15",
            "steps": 8500,
            "totalKilocalories": 2200,
            "restingHeartRate": 58,
            "vo2Max": 42.5,
        }]
        result = process_daily_stats(raw)
        assert not result.empty
        assert result["steps"].iloc[0] == 8500
        assert result["calories"].iloc[0] == 2200.0
        assert result["resting_hr"].iloc[0] == 58
        assert result["vo2_max"].iloc[0] == 42.5

    def test_missing_date(self):
        raw = [{"steps": 5000}]
        result = process_daily_stats(raw)
        assert result.empty

    def test_duplicate_dates_deduplicated(self):
        raw = [
            {"calendarDate": "2024-01-15", "steps": 5000, "totalKilocalories": 2000},
            {"calendarDate": "2024-01-15", "steps": 6000, "totalKilocalories": 2200},
        ]
        result = process_daily_stats(raw)
        assert len(result) == 1


class TestCapOutliers:
    def test_no_outliers(self):
        df = pd.DataFrame({"val": [10, 11, 12, 13, 10, 11, 12]})
        result = cap_outliers(df, "val")
        assert result["val"].tolist() == [10, 11, 12, 13, 10, 11, 12]

    def test_outlier_capped(self):
        df = pd.DataFrame({"val": [10] * 50 + [10000]})
        result = cap_outliers(df, "val")
        assert result["val"].max() < 10000

    def test_fewer_than_4_points_no_change(self):
        df = pd.DataFrame({"val": [1, 100]})
        result = cap_outliers(df, "val")
        assert result["val"].max() == 100

    def test_missing_column(self):
        df = pd.DataFrame({"x": [1, 2, 3]})
        result = cap_outliers(df, "nonexistent")
        assert result is df


class TestResample:
    def test_resample_hourly(self):
        df = pd.DataFrame({"timestamp": pd.date_range("2024-01-01", periods=3, freq="30min"), "value": [1, 2, 3]})
        result = resample_data(df, "value", "1h")
        assert len(result) <= 3

    def test_resample_hourly_empty(self):
        result = resample_data(pd.DataFrame(), "value", "1h")
        assert result.empty

    def test_resample_daily(self):
        df = pd.DataFrame({"timestamp": pd.date_range("2024-01-01", periods=48, freq="1h"), "value": range(48)})
        result = resample_data(df, "value", "1D")
        assert len(result) == 2

    def test_resample_daily_empty(self):
        result = resample_data(pd.DataFrame(), "value", "1D")
        assert result.empty

    def test_resample_daily_any(self):
        df = pd.DataFrame({
            "timestamp": [datetime.now(), datetime.now()],
            "value": [60, 70],
        })
        result = resample_data(df, "value", "1D")
        assert not result.empty

    def test_resample_daily_empty_any(self):
        result = resample_data(pd.DataFrame(), "value", "1D")
        assert result.empty
