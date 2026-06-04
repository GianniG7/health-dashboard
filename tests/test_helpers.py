from datetime import date, timedelta

from utils.helpers import date_range, fmt_time, fmt_percent, fmt_num, day_name_abbr, week_boundaries


class TestDateRange:
    def test_single_day(self):
        d = date(2024, 1, 15)
        result = list(date_range(d, d))
        assert result == [d]

    def test_multiple_days(self):
        start = date(2024, 1, 1)
        end = date(2024, 1, 5)
        result = list(date_range(start, end))
        assert len(result) == 5
        assert result[0] == date(2024, 1, 1)
        assert result[-1] == date(2024, 1, 5)

    def test_reversed_raises(self):
        start = date(2024, 1, 10)
        end = date(2024, 1, 5)
        result = list(date_range(start, end))
        assert len(result) == 0


class TestFmtTime:
    def test_hours_and_minutes(self):
        assert fmt_time(4500) == "1h 15m"

    def test_only_minutes(self):
        assert fmt_time(900) == "15m"

    def test_zero(self):
        assert fmt_time(0) == "0m"

    def test_exact_hour(self):
        assert fmt_time(3600) == "1h 0m"


class TestFmtPercent:
    def test_basic(self):
        assert fmt_percent(85.3) == "85%"

    def test_whole_number(self):
        assert fmt_percent(100) == "100%"

    def test_zero(self):
        assert fmt_percent(0) == "0%"


class TestFmtNum:
    def test_thousands(self):
        assert fmt_num(1999) == "2K"

    def test_millions(self):
        assert fmt_num(2_300_000) == "2.3M"

    def test_under_thousand(self):
        assert fmt_num(999) == "999"

    def test_zero(self):
        assert fmt_num(0) == "0"


class TestDayNameAbbr:
    def test_monday(self):
        assert day_name_abbr(date(2024, 1, 1)) == "Mon"

    def test_sunday(self):
        assert day_name_abbr(date(2024, 1, 7)) == "Sun"


class TestWeekBoundaries:
    def test_midweek(self):
        d = date(2024, 1, 17)  # Wednesday
        start, end = week_boundaries(d)
        assert start.weekday() == 0  # Monday
        assert end.weekday() == 6  # Sunday
        assert end - start == timedelta(days=6)

    def test_sunday(self):
        d = date(2024, 1, 7)  # Sunday
        start, end = week_boundaries(d)
        assert start == date(2024, 1, 1)  # Monday
        assert end == date(2024, 1, 7)  # Sunday
