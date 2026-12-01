"""Тесты normalize.py."""

from __future__ import annotations

import pytest
from times.normalize import parse_datetime, strip_tracking, normalize_title


def test_strip_tracking_removes_utm():
    url = (
        "https://example.com/article?utm_source=deepmind"
        "&utm_medium=referral&utm_campaign=gdm"
    )
    assert strip_tracking(url) == "https://example.com/article"


def test_strip_tracking_keeps_real_params():
    url = "https://example.com/article?page=2&q=ai"
    assert strip_tracking(url) == "https://example.com/article?page=2&q=ai"


def test_strip_tracking_no_query():
    assert strip_tracking("https://example.com/article") == "https://example.com/article"


def test_strip_tracking_empty():
    assert strip_tracking("") == ""


def test_normalize_title_collapses_spaces():
    assert normalize_title("  Hello   World  ") == "Hello World"
    assert normalize_title("") == ""


def test_parse_datetime_iso():
    dt = parse_datetime("2026-11-27T10:00:00Z")
    assert dt is not None
    assert dt.year == 2026 and dt.month == 11 and dt.day == 27


def test_parse_datetime_rfc822():
    dt = parse_datetime("Fri, 27 Nov 2026 10:00:00 GMT")
    assert dt is not None
    assert dt.year == 2026 and dt.month == 11 and dt.day == 27


def test_parse_datetime_month_year():
    dt = parse_datetime("November 2026")
    assert dt is not None
    assert dt.year == 2026 and dt.month == 11


def test_parse_datetime_day_month_year():
    dt = parse_datetime("Nov 9, 2026")
    assert dt is not None
    assert dt.year == 2026 and dt.month == 11 and dt.day == 9


def test_parse_datetime_unknown_returns_none():
    assert parse_datetime("not a date") is None
    assert parse_datetime("") is None
    assert parse_datetime(None) is None
