import pandas as pd
import numpy as np
from datetime import datetime, timedelta

from analytics.predictions import (
    forecast_simple, _compute_ci, forecast_hrv, forecast_sleep,
    forecast_stress, forecast_readiness,
)


class TestForecastSimple:
    def test_returns_forecast_with_sufficient_data(self):
        series = pd.Series(50 + 5 * np.sin(np.arange(30) * 0.3))
        result = forecast_simple(series, periods=7)
        assert result is not None
        assert len(result) == 7

    def test_returns_none_with_insufficient_data(self):
        series = pd.Series([1, 2, 3])
        result = forecast_simple(series, periods=7)
        assert result is None

    def test_returns_numpy_array(self):
        series = pd.Series(50 + np.random.normal(0, 5, 14))
        result = forecast_simple(series, periods=3)
        assert isinstance(result, np.ndarray)


class TestComputeCI:
    def test_returns_lower_and_upper(self):
        series = pd.Series(50 + 5 * np.sin(np.arange(30) * 0.3))
        forecast = np.array([55, 56, 57])
        lower, upper = _compute_ci(series, forecast)
        assert len(lower) == 3
        assert len(upper) == 3
        assert (lower <= upper).all()

    def test_ci_widens_with_horizon(self):
        series = pd.Series(50 + np.random.normal(0, 5, 30))
        forecast = np.array([55, 56, 57, 58, 59, 60, 61])
        lower, upper = _compute_ci(series, forecast)
        margins = upper - lower
        assert margins[0] < margins[-1]

    def test_short_series_fallback(self):
        series = pd.Series([50, 51])
        forecast = np.array([52])
        lower, upper = _compute_ci(series, forecast)
        assert (lower <= upper).all()


class TestForecastHRV:
    def test_returns_prediction_with_valid_data(self, sample_hrv_df):
        result = forecast_hrv(sample_hrv_df, periods=7)
        assert result is not None
        dates, vals, lower, upper = result
        assert len(dates) == 7
        assert len(vals) == 7
        assert len(lower) == 7
        assert len(upper) == 7

    def test_returns_none_with_empty_df(self):
        assert forecast_hrv(pd.DataFrame()) is None

    def test_dates_are_future(self, sample_hrv_df):
        dates, _, _, _ = forecast_hrv(sample_hrv_df, periods=7)
        today = pd.Timestamp.today().normalize()
        assert all(d > today for d in dates)


class TestForecastSleep:
    def test_returns_prediction_with_valid_data(self, sample_sleep_df):
        result = forecast_sleep(sample_sleep_df, periods=7)
        assert result is not None
        dates, vals, lower, upper = result
        assert len(dates) == 7
        assert len(vals) == 7

    def test_returns_none_with_empty_df(self):
        assert forecast_sleep(pd.DataFrame()) is None

    def test_values_in_hours(self, sample_sleep_df):
        _, vals, _, _ = forecast_sleep(sample_sleep_df, periods=7)
        assert all(4 <= v <= 12 for v in vals)


class TestForecastStress:
    def test_returns_prediction_with_valid_data(self):
        series = pd.Series(40 + 10 * np.sin(np.arange(30) * 0.3))
        result = forecast_stress(series, periods=7)
        assert result is not None
        dates, vals, lower, upper = result
        assert len(dates) == 7
        assert len(vals) == 7

    def test_returns_none_with_insufficient_data(self):
        series = pd.Series([30, 40])
        result = forecast_stress(series, periods=7)
        assert result is None


class TestForecastReadiness:
    def test_uses_correct_formula(self):
        series = pd.Series([80] * 14, dtype=float)
        recovery = pd.Series([60] * 14, dtype=float)
        hrv = pd.Series([70] * 14, dtype=float)
        result = forecast_readiness(series, recovery, hrv, periods=3)
        assert result is not None
        _, vals, _, _ = result
        expected = round(0.35 * 80 + 0.40 * 60 + 0.25 * 70)
        assert abs(vals[0] - expected) < 2

    def test_falls_back_without_hrv(self):
        series = pd.Series([80] * 14, dtype=float)
        recovery = pd.Series([60] * 14, dtype=float)
        result = forecast_readiness(series, recovery, periods=3)
        assert result is not None
        _, vals, _, _ = result
        expected = round(0.35 * 80 + 0.65 * 60)
        assert abs(vals[0] - expected) < 2

    def test_returns_none_with_insufficient_sleep(self):
        series = pd.Series([80] * 3, dtype=float)
        recovery = pd.Series([60] * 14, dtype=float)
        result = forecast_readiness(series, recovery, periods=3)
        assert result is None
