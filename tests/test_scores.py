import pandas as pd
import numpy as np

from analytics.scores import (
    compute_sleep_score, compute_recovery_score, compute_readiness_score,
    compute_all_scores,
)


class TestComputeSleepScore:
    def test_perfect_sleep(self):
        score = compute_sleep_score(
            duration_hours=9.0, efficiency=0.95,
            light_pct=50, deep_pct=20, rem_pct=25,
            consistency_7d=0,
        )
        assert score == 100

    def test_poor_sleep(self):
        score = compute_sleep_score(
            duration_hours=4.0, efficiency=0.50,
            light_pct=80, deep_pct=5, rem_pct=5,
            consistency_7d=5,
        )
        assert score <= 55

    def test_score_range(self):
        score = compute_sleep_score(7.0, 0.85, 50, 20, 25, 0.5)
        assert 0 <= score <= 100

    def test_consistency_penalty(self):
        good = compute_sleep_score(7.0, 0.85, 50, 20, 25, 0)
        bad = compute_sleep_score(7.0, 0.85, 50, 20, 25, 10)
        assert good > bad


class TestComputeRecoveryScore:
    def test_good_recovery(self):
        score = compute_recovery_score(hrv_trend=200, resting_hr=45, avg_stress=10, body_battery_recharge=90)
        assert score >= 80

    def test_poor_recovery(self):
        score = compute_recovery_score(hrv_trend=20, resting_hr=80, avg_stress=80, body_battery_recharge=10)
        assert score < 40

    def test_score_range(self):
        score = compute_recovery_score(50, 65, 40, 50)
        assert 0 <= score <= 100


class TestComputeReadinessScore:
    def test_good_readiness(self):
        score = compute_readiness_score(90, 90, 80)
        assert score >= 80

    def test_readiness_weights(self):
        low_sleep = compute_readiness_score(20, 90, 80)
        low_recovery = compute_readiness_score(90, 20, 80)
        assert low_recovery < low_sleep  # recovery has higher weight


class TestComputeAllScores:
    def test_all_data_present(self, sample_sleep_df, sample_hrv_df,
                              sample_stress_df, sample_body_battery_df,
                              sample_daily_stats_df, sample_sleep_stages_df):
        scores = compute_all_scores(
            sample_sleep_df, sample_hrv_df, sample_stress_df,
            sample_body_battery_df, sample_daily_stats_df,
            sleep_stages_df=sample_sleep_stages_df,
        )
        assert "sleep" in scores
        assert "recovery" in scores
        assert "readiness" in scores
        assert scores["sleep"] is not None
        assert scores["recovery"] is not None
        assert scores["readiness"] is not None
        assert all(0 <= v <= 100 for v in scores.values() if v is not None)

    def test_empty_data(self):
        scores = compute_all_scores(
            pd.DataFrame(), pd.DataFrame(), pd.DataFrame(),
            pd.DataFrame(), pd.DataFrame(),
        )
        assert scores["sleep"] is None
        assert scores["recovery"] is None
        assert scores["readiness"] is None

    def test_sleep_score_uses_stage_data(self, sample_sleep_df, sample_sleep_stages_df):
        with_stages = compute_all_scores(
            sample_sleep_df, pd.DataFrame(), pd.DataFrame(),
            pd.DataFrame(), pd.DataFrame(),
            sleep_stages_df=sample_sleep_stages_df,
        )
        without_stages = compute_all_scores(
            sample_sleep_df, pd.DataFrame(), pd.DataFrame(),
            pd.DataFrame(), pd.DataFrame(),
        )
        assert with_stages["sleep"] is not None
        assert without_stages["sleep"] is not None
        assert with_stages["recovery"] is None
        assert without_stages["recovery"] is None

    def test_missing_sleep_columns(self):
        df = pd.DataFrame({"date": ["2024-01-01"], "duration_seconds": [28800]})
        scores = compute_all_scores(
            df, pd.DataFrame(), pd.DataFrame(),
            pd.DataFrame(), pd.DataFrame(),
        )
        assert scores["sleep"] is not None

    def test_readiness_requires_both_sleep_and_recovery(self):
        scores = compute_all_scores(
            pd.DataFrame(), pd.DataFrame(), pd.DataFrame(),
            pd.DataFrame(), pd.DataFrame(),
        )
        assert scores["readiness"] is None
