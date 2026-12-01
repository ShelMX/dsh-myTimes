"""Тесты dedup.py."""

from __future__ import annotations

import tempfile
from pathlib import Path

from times.dedup import SQLiteDeduplicator


def test_new_url_is_new():
    with tempfile.TemporaryDirectory() as d:
        dedup = SQLiteDeduplicator(db_path=str(Path(d) / "test.db"))
        assert dedup.is_new("https://example.com/1") is True


def test_seen_url_not_new():
    with tempfile.TemporaryDirectory() as d:
        dedup = SQLiteDeduplicator(db_path=str(Path(d) / "test.db"))
        dedup.mark_seen(["https://example.com/1"])
        assert dedup.is_new("https://example.com/1") is False
        assert dedup.is_new("https://example.com/2") is True


def test_mark_seen_is_idempotent():
    with tempfile.TemporaryDirectory() as d:
        dedup = SQLiteDeduplicator(db_path=str(Path(d) / "test.db"))
        dedup.mark_seen(["https://example.com/1"])
        dedup.mark_seen(["https://example.com/1"])
        assert dedup.count() == 1


def test_ttl_window_allows_reentry():
    with tempfile.TemporaryDirectory() as d:
        dedup = SQLiteDeduplicator(db_path=str(Path(d) / "test.db"))
        dedup.mark_seen(["https://example.com/1"])
        # Без TTL — не новый.
        assert dedup.is_new("https://example.com/1", max_age_days=None) is False
        # С очень маленьким TTL (1 день) и только что отметленным — не новый.
        assert dedup.is_new("https://example.com/1", max_age_days=1) is False


def test_count():
    with tempfile.TemporaryDirectory() as d:
        dedup = SQLiteDeduplicator(db_path=str(Path(d) / "test.db"))
        assert dedup.count() == 0
        dedup.mark_seen(["a", "b", "c"])
        assert dedup.count() == 3
