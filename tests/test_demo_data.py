import pandas as pd

from data.demo_data import generate_demo_data


class TestGenerateDemoData:
    def test_returns_all_keys(self):
        data = generate_demo_data(days=30)
        expected_keys = {"heart_rate", "hrv", "stress", "body_battery", "sleep", "sleep_stages", "daily_stats"}
        assert set(data.keys()) == expected_keys

    def test_heart_rate_has_required_columns(self):
        data = generate_demo_data(days=7)
        assert "timestamp" in data["heart_rate"].columns
        assert "value" in data["heart_rate"].columns
        assert len(data["heart_rate"]) >= 7 * 24

    def test_hrv_has_daily_values(self):
        data = generate_demo_data(days=30)
        assert len(data["hrv"]) == 30
        assert "date" in data["hrv"].columns
        assert "value" in data["hrv"].columns
        assert data["hrv"]["value"].between(20, 120).all()

    def test_stress_values_in_range(self):
        data = generate_demo_data(days=7)
        assert data["stress"]["value"].between(0, 100).all()

    def test_body_battery_in_range(self):
        data = generate_demo_data(days=7)
        assert data["body_battery"]["value"].between(5, 100).all()

    def test_sleep_duration_reasonable(self):
        data = generate_demo_data(days=30)
        durations = data["sleep"]["duration_seconds"] / 3600
        assert durations.between(4.5, 10).all()

    def test_sleep_score_in_range(self):
        data = generate_demo_data(days=30)
        assert data["sleep"]["sleep_score"].between(30, 100).all()

    def test_sleep_stages_sum_to_duration(self):
        data = generate_demo_data(days=30)
        for _, sleep_row in data["sleep"].iterrows():
            date = sleep_row["date"]
            stage_total = data["sleep_stages"][data["sleep_stages"]["date"] == date]["duration_seconds"].sum()
            assert abs(stage_total - sleep_row["duration_seconds"]) < 60  # within 60s

    def test_daily_stats_columns(self):
        data = generate_demo_data(days=30)
        assert "steps" in data["daily_stats"].columns
        assert "calories" in data["daily_stats"].columns
        assert "resting_hr" in data["daily_stats"].columns
        assert "vo2_max" in data["daily_stats"].columns

    def test_steps_in_range(self):
        data = generate_demo_data(days=30)
        assert data["daily_stats"]["steps"].between(1000, 25000).all()

    def test_default_days(self):
        data = generate_demo_data()
        assert len(data["hrv"]) == 30  # default is 30
