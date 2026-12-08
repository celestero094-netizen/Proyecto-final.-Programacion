"""Cálculos financieros, fechas y formato para MyFinance."""

from __future__ import annotations

import math
from datetime import date, datetime, timedelta

from utils.constants import MONTH_ABBR, MONTHS_ES


# ------------------------------------------------------------------- fechas
def today() -> date:
    return date.today()


def today_iso() -> str:
    return date.today().isoformat()


def parse_date(value: str | date | None) -> date | None:
    if not value:
        return None
    if isinstance(value, date):
        return value
    try:
        return date.fromisoformat(str(value)[:10])
    except (ValueError, TypeError):
        return None


def month_key(value: date | str | None = None) -> str:
    if value is None:
        value = date.today()
    if isinstance(value, str):
        parsed = parse_date(value)
        value = parsed or date.today()
    return value.strftime("%Y-%m")


def shift_month(month: str, delta: int) -> str:
    year, mon = [int(part) for part in month.split("-")]
    index = (year * 12 + (mon - 1)) + delta
    new_year, new_mon = divmod(index, 12)
    return f"{new_year:04d}-{new_mon + 1:02d}"


def month_bounds(month: str) -> tuple[date, date]:
    year, mon = [int(part) for part in month.split("-")]
    start = date(year, mon, 1)
    if mon == 12:
        end = date(year, 12, 31)
    else:
        end = date(year, mon + 1, 1) - timedelta(days=1)
    return start, end


def month_label(month: str, capitalize: bool = False, short: bool = False) -> str:
    year, mon = [int(part) for part in month.split("-")]
    names = MONTH_ABBR if short else MONTHS_ES
    text = f"{names[mon - 1]} {year}"
    return text[0].upper() + text[1:] if capitalize else text


def month_options(past: int = 11, future: int = 0) -> list[tuple[str, str]]:
    current = month_key()
    keys = [shift_month(current, offset) for offset in range(future, -past - 1, -1)]
    return [(key, month_label(key, capitalize=True)) for key in keys]


def last_month_keys(count: int, end: str | None = None) -> list[str]:
    end = end or month_key()
    return [shift_month(end, offset) for offset in range(-(count - 1), 1)]


def resolve_period(
    preset: str,
    custom_start: date | None = None,
    custom_end: date | None = None,
) -> tuple[date, date]:
    today_date = date.today()
    if preset == "Esta semana":
        start = today_date - timedelta(days=today_date.weekday())
        return start, today_date
    if preset == "Este mes":
        start = today_date.replace(day=1)
        return start, today_date
    if preset == "Este año":
        return date(today_date.year, 1, 1), today_date
    start = custom_start or today_date.replace(day=1)
    end = custom_end or today_date
    if start > end:
        start, end = end, start
    return start, end


def previous_period(start: date, end: date) -> tuple[date, date]:
    length = (end - start).days + 1
    previous_end = start - timedelta(days=1)
    previous_start = previous_end - timedelta(days=length - 1)
    return previous_start, previous_end


def period_label(preset: str, start: date, end: date) -> str:
    if preset == "Este mes":
        return month_label(month_key(start), capitalize=True)
    if preset == "Este año":
        return str(start.year)
    if preset == "Esta semana":
        return f"{short_date(start)} – {short_date(end)}"
    return format_range(start, end)


def format_range(start: date, end: date) -> str:
    if start.year == end.year and start.month == end.month:
        return f"{start.day}–{end.day} {MONTH_ABBR[start.month - 1]} {start.year}"
    if start.year == end.year:
        return (
            f"{start.day} {MONTH_ABBR[start.month - 1]} – "
            f"{end.day} {MONTH_ABBR[end.month - 1]} {start.year}"
        )
    return f"{short_date(start, True)} – {short_date(end, True)}"


def short_date(value: str | date, include_year: bool = False) -> str:
    parsed = parse_date(value)
    if not parsed:
        return ""
    text = f"{parsed.day} {MONTH_ABBR[parsed.month - 1]}"
    return f"{text} {parsed.year}" if include_year else text


def human_date(value: str | date, include_year: bool = True) -> str:
    parsed = parse_date(value)
    if not parsed:
        return "—"
    text = f"{parsed.day} {MONTH_ABBR[parsed.month - 1]}"
    return f"{text} {parsed.year}" if include_year else text


def current_month_label(capitalize: bool = True) -> str:
    return month_label(month_key(), capitalize=capitalize)


def days_until(value: str | date | None) -> int | None:
    parsed = parse_date(value)
    if not parsed:
        return None
    return (parsed - date.today()).days


def due_text(value: str | date | None) -> str:
    days = days_until(value)
    if days is None:
        return "Sin fecha"
    if days == 0:
        return "Vence hoy"
    if days == 1:
        return "Vence mañana"
    if days > 1:
        return f"En {days} días"
    if days == -1:
        return "Venció ayer"
    return f"Venció hace {abs(days)} días"


def month_progress(month: str) -> dict:
    start, end = month_bounds(month)
    total_days = (end - start).days + 1
    elapsed = min(max((date.today() - start).days + 1, 0), total_days)
    return {
        "start": start,
        "end": end,
        "total_days": total_days,
        "elapsed_days": elapsed,
        "percent": round(elapsed / total_days * 100, 1) if total_days else 0,
    }


def week_buckets(month: str) -> list[tuple[int, date, date]]:
    start, end = month_bounds(month)
    buckets: list[tuple[int, date, date]] = []
    current = start
    week = 1
    while current <= end:
        bucket_end = min(current + timedelta(days=6), end)
        buckets.append((week, current, bucket_end))
        current = bucket_end + timedelta(days=1)
        week += 1
    return buckets


# ---------------------------------------------------------------- cantidades
def safe_div(numerator: float, denominator: float) -> float:
    return numerator / denominator if denominator else 0.0


def percentage(part: float, total: float) -> float:
    return round(safe_div(part, total) * 100, 1)


def savings_rate(income: float, expenses: float) -> float:
    if income <= 0:
        return 0.0
    return round((income - expenses) / income * 100, 1)


def balance(income: float, expenses: float) -> float:
    return round(income - expenses, 2)


def change_percent(current: float, previous: float) -> float | None:
    if previous == 0:
        return None
    return round((current - previous) / abs(previous) * 100, 1)


def format_money(value: float | int | None, symbol: str = "$") -> str:
    value = float(value or 0)
    sign = "-" if value < 0 else ""
    formatted = f"{abs(value):,.2f}"
    return f"{sign}{symbol}{formatted}"


def format_money_plain(value: float | int | None) -> str:
    return f"{float(value or 0):,.2f}"


def compact_money(value: float | int | None, symbol: str = "$") -> str:
    value = float(value or 0)
    sign = "-" if value < 0 else ""
    absolute = abs(value)
    if absolute >= 1_000_000:
        return f"{sign}{symbol}{absolute / 1_000_000:.1f}M"
    if absolute >= 1_000:
        return f"{sign}{symbol}{absolute / 1_000:.1f}k"
    return f"{sign}{symbol}{absolute:,.0f}"


def clamp(value: float, minimum: float = 0.0, maximum: float = 100.0) -> float:
    return max(minimum, min(maximum, value))


def goal_financials(goal: dict) -> dict:
    target = float(goal.get("target_amount") or 0)
    saved = float(goal.get("saved_amount") or 0)
    remaining = max(0.0, round(target - saved, 2))
    progress = clamp(safe_div(saved, target) * 100, 0, 100) if target else 0.0
    deadline = parse_date(goal.get("deadline"))
    days_left = (deadline - date.today()).days if deadline else None
    monthly = weekly = None
    overdue = False
    if remaining > 0 and days_left is not None:
        if days_left <= 0:
            overdue = True
        else:
            months = max(1, math.ceil(days_left / 30.44))
            weeks = max(1, math.ceil(days_left / 7))
            monthly = round(remaining / months, 2)
            weekly = round(remaining / weeks, 2)
    return {
        "target": target,
        "saved": saved,
        "remaining": remaining,
        "progress": round(progress, 1),
        "achieved": remaining <= 0,
        "deadline": deadline,
        "days_left": days_left,
        "monthly_required": monthly,
        "weekly_required": weekly,
        "overdue": overdue,
    }


def parse_period_input(value) -> tuple[date | None, date | None]:
    if isinstance(value, (tuple, list)) and len(value) == 2:
        return parse_date(value[0]), parse_date(value[1])
    parsed = parse_date(value)
    return parsed, parsed


def months_between(start: date, end: date) -> list[str]:
    if start > end:
        return []
    keys: list[str] = []
    current = start.replace(day=1)
    last = end.replace(day=1)
    while current <= last:
        keys.append(current.strftime("%Y-%m"))
        current = (current.replace(day=28) + timedelta(days=4)).replace(day=1)
    return keys


def timestamp_slug() -> str:
    return datetime.now().strftime("%Y%m%d_%H%M")
