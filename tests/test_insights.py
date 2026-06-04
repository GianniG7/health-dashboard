import pandas as pd
import numpy as np

from analytics.insights import (
    trends_text, score_interp, hrv_insight, sleep_insight,
    readiness_advice, generate_insights, detect_anomalies,
)


class TestTrendsText:
    def test_both_changes(self):
        result = trends_text("HRV", wow_change=5, mom_change=3)
        assert "HRV" in result
        assert "up" in result
        assert "5%" in result

    def test_only_wow(self):
        result = trends_text("Steps", wow_change=-10, mom_change=None)
        assert "10%" in result
        assert "down" in result

    def test_no_changes(self):
        result = trends_text("Sleep", wow_change=None, mom_change=None)
        assert "insufficient data" in result


class TestScoreInterp:
    def test_excellent(self):
        result = score_interp(90, "Sleep")
        assert "Excellent" in result

    def test_good(self):
        result = score_interp(75, "Recovery")
        assert "Good" in result

    def test_fair(self):
        result = score_interp(60, "Readiness")
        assert "Fair" in result

    def test_needs_attention(self):
        result = score_interp(30, "Sleep")
        assert "Needs attention" in result

    def test_none(self):
        result = score_interp(None, "Sleep")
        assert "No sleep" in result


class TestHRVInsight:
    def test_upward_trend(self):
        result = hrv_insight(hrv_value=65, hrv_trend=5.0)
        assert "trending up" in result

    def test_downward_trend(self):
        result = hrv_insight(hrv_value=40, hrv_trend=-8.0)
        assert "trending down" in result

    def test_zero_trend_stable(self):
        result = hrv_insight(hrv_value=50, hrv_trend=0.0)
        assert "Stable" in result

    def test_none_value(self):
        result = hrv_insight(hrv_value=None, hrv_trend=None)
        assert "No HRV data" in result


class TestSleepInsight:
    def test_short_duration(self):
        result = sleep_insight(sleep_score=70, duration_h=5, deep_pct=20, rem_pct=25)
        assert "at least 7 hours" in result

    def test_low_deep_sleep(self):
        result = sleep_insight(sleep_score=70, duration_h=8, deep_pct=10, rem_pct=25)
        assert "Deep sleep is low" in result

    def test_low_rem(self):
        result = sleep_insight(sleep_score=70, duration_h=8, deep_pct=20, rem_pct=10)
        assert "REM sleep is low" in result

    def test_balanced(self):
        result = sleep_insight(sleep_score=80, duration_h=8, deep_pct=20, rem_pct=25)
        assert "balanced" in result

    def test_no_data(self):
        result = sleep_insight(sleep_score=None, duration_h=0, deep_pct=0, rem_pct=0)
        assert "No sleep data yet" in result


class TestReadinessAdvice:
    def test_high_readiness(self):
        result = readiness_advice(85)
        assert "High readiness" in result

    def test_moderate(self):
        result = readiness_advice(65)
        assert "Moderate readiness" in result

    def test_low(self):
        result = readiness_advice(40)
        assert "Low readiness" in result

    def test_none(self):
        result = readiness_advice(None)
        assert "Keep tracking" in result


class TestGenerateInsights:
    def test_empty_data_returns_not_enough(self):
        result = generate_insights({})
        assert len(result) == 1
        assert "Not Enough Data" in result[0]["title"]

    def test_low_hrv_detected(self):
        data = {
            "hrv": pd.DataFrame({"value": [100] * 6 + [30]}),
            "stress": pd.DataFrame(),
            "sleep": pd.DataFrame(),
            "body_battery": pd.DataFrame(),
            "daily_stats": pd.DataFrame(),
        }
        result = generate_insights(data)
        titles = [r["title"] for r in result]
        assert "HRV Drop Detected" in titles

    def test_low_sleep_detected(self):
        data = {
            "hrv": pd.DataFrame(),
            "stress": pd.DataFrame(),
            "sleep": pd.DataFrame({"duration_seconds": [14400], "sleep_score": [50]}),
            "body_battery": pd.DataFrame(),
            "daily_stats": pd.DataFrame(),
        }
        result = generate_insights(data)
        titles = [r["title"] for r in result]
        assert "Low Sleep Duration" in titles

    def test_low_steps_detected(self):
        data = {
            "hrv": pd.DataFrame(),
            "stress": pd.DataFrame(),
            "sleep": pd.DataFrame(),
            "body_battery": pd.DataFrame(),
            "daily_stats": pd.DataFrame({"steps": [3000] * 7}),
        }
        result = generate_insights(data)
        titles = [r["title"] for r in result]
        assert "Low Activity" in titles


class TestDetectAnomalies:
    def test_no_anomalies_with_few_points(self):
        data = {
            "hrv": pd.DataFrame({"value": [50, 51, 52]}),
            "sleep": pd.DataFrame({"duration_seconds": [28000]}),
        }
        result = detect_anomalies(data)
        assert len(result) == 0

    def test_hrv_anomaly_detected(self):
        data = {
            "hrv": pd.DataFrame({"value": [50] * 13 + [20]}),
            "sleep": pd.DataFrame({"duration_seconds": [28000] * 14}),
        }
        result = detect_anomalies(data)
        assert len(result) >= 1
        assert any(r["metric"] == "HRV" for r in result)
