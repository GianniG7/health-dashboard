import pandas as pd
import numpy as np

from analytics.trends import (
    rolling_avg, week_over_week, month_over_month,
    baseline_vs_current, day_comparison, trend_direction,
)


class TestRollingAvg:
    def test_simple_rolling(self):
        df = pd.DataFrame({"val": [1, 2, 3, 4, 5]})
        result = rolling_avg(df, "val", window=3)
        expected = pd.Series([1, 1.5, 2, 3, 4], name="val")
        pd.testing.assert_series_equal(result, expected)

    def test_empty_df(self):
        result = rolling_avg(pd.DataFrame(), "val")
        assert result.empty

    def test_missing_column(self):
        df = pd.DataFrame({"x": [1, 2, 3]})
        result = rolling_avg(df, "val")
        assert result.empty


class TestWeekOverWeek:
    def test_positive_change(self):
        df = pd.DataFrame({"val": [50] * 7 + [60] * 7})
        delta_pct, delta_abs = week_over_week(df, "val")
        assert delta_pct is not None
        assert delta_abs is not None
        assert delta_pct > 0

    def test_negative_change(self):
        df = pd.DataFrame({"val": [60] * 7 + [50] * 7})
        delta_pct, delta_abs = week_over_week(df, "val")
        assert delta_pct < 0

    def test_insufficient_data(self):
        df = pd.DataFrame({"val": [1, 2, 3]})
        delta_pct, delta_abs = week_over_week(df, "val")
        assert delta_pct is None
        assert delta_abs is None

    def test_zero_prev_avg_returns_none(self):
        df = pd.DataFrame({"val": [0] * 7 + [10] * 7})
        delta_pct, delta_abs = week_over_week(df, "val")
        assert delta_pct is None


class TestMonthOverMonth:
    def test_positive_change(self):
        df = pd.DataFrame({"val": [50] * 30 + [60] * 30})
        delta_pct, delta_abs = month_over_month(df, "val")
        assert delta_pct is not None
        assert delta_abs is not None
        assert delta_pct > 0

    def test_insufficient_data(self):
        df = pd.DataFrame({"val": [1] * 30})
        delta_pct, delta_abs = month_over_month(df, "val")
        assert delta_pct is None  # needs 60


class TestBaselineVsCurrent:
    def test_positive_change(self):
        df = pd.DataFrame({"val": [40] * 37 + [60] * 7})
        delta_pct, delta_abs = baseline_vs_current(df, "val", baseline_days=30)
        assert delta_pct is not None
        assert delta_pct > 0

    def test_insufficient_data(self):
        df = pd.DataFrame({"val": [1, 2, 3]})
        delta_pct, delta_abs = baseline_vs_current(df, "val", baseline_days=30)
        assert delta_pct is None


class TestDayComparison:
    def test_returns_dow_aggregation(self):
        df = pd.DataFrame({
            "date": pd.date_range("2024-01-01", periods=14, freq="D"),
            "val": range(14),
        })
        result = day_comparison(df, "val", label_col="date")
        assert not result.empty
        assert list(result.index) == ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
        assert "mean" in result.columns
        assert "std" in result.columns

    def test_empty_df(self):
        result = day_comparison(pd.DataFrame(), "val")
        assert result.empty

    def test_with_timestamp_column(self):
        df = pd.DataFrame({
            "timestamp": pd.date_range("2024-01-01", periods=14, freq="D"),
            "val": range(14),
        })
        result = day_comparison(df, "val")
        assert not result.empty


class TestTrendDirection:
    def test_improving(self):
        series = pd.Series([1, 2, 3, 4, 5, 6, 7])
        assert trend_direction(series) == "improving"

    def test_declining(self):
        series = pd.Series([7, 6, 5, 4, 3, 2, 1])
        assert trend_direction(series) == "declining"

    def test_stable(self):
        series = pd.Series([5, 5, 5, 5, 5, 5, 5])
        assert trend_direction(series) == "stable"

    def test_short_series(self):
        series = pd.Series([1, 2])
        assert trend_direction(series) == "stable"
