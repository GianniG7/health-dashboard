from datetime import datetime, timedelta, date


def date_range(start: date, end: date):
    d = start
    while d <= end:
        yield d
        d += timedelta(days=1)


def fmt_time(seconds: int) -> str:
    h = seconds // 3600
    m = (seconds % 3600) // 60
    if h > 0:
        return f"{h}h {m}m"
    return f"{m}m"


def fmt_percent(val: float) -> str:
    return f"{val:.0f}%"


def fmt_num(val: float) -> str:
    if val >= 1_000_000:
        return f"{val/1_000_000:.1f}M"
    elif val >= 1_000:
        return f"{val/1_000:.0f}K"
    return f"{val:.0f}"


def day_name_abbr(d: date) -> str:
    return d.strftime("%a")


def week_boundaries(d: date) -> tuple[date, date]:
    start = d - timedelta(days=d.weekday())
    end = start + timedelta(days=6)
    return start, end
