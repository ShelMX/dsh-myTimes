"""Тесты filter_.py."""

from __future__ import annotations

import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

from times.dedup import SQLiteDeduplicator
from times.filter_ import filter_items, in_window, is_relevant
from times.models import NewsItem


def make_item(title="LLM agents are here", content="", url="https://example.com/1", source="Habr", published=None):
    if published is None:
        published = (datetime.now(timezone.utc) - timedelta(hours=3)).isoformat()
    return NewsItem(
        id=url,
        url=url,
        title=title,
        source=source,
        source_type="rss",
        published_at=published,
        content_md=content,
    )


def test_is_relevant_by_title_keyword():
    item = make_item(title="New LLM model released", content="")
    assert is_relevant(item, ["llm", "agent"]) is True


def test_is_relevant_by_content_keyword():
    item = make_item(title="Random thing", content="This is about agents and harness")
    assert is_relevant(item, ["agent", "harness"]) is True


def test_is_not_relevant():
    item = make_item(title="Cooking pasta", content="Flour and water")
    assert is_relevant(item, ["llm", "agent", "harness"]) is False


def test_in_window_within():
    now = datetime.now(timezone.utc)
    item = make_item(published=(now - timedelta(hours=3)).isoformat())
    assert in_window(item, now - timedelta(days=1), now) is True


def test_in_window_outside():
    now = datetime.now(timezone.utc)
    item = make_item(published=(now - timedelta(days=30)).isoformat())
    assert in_window(item, now - timedelta(days=1), now) is False


def test_in_window_no_date_kept():
    now = datetime.now(timezone.utc)
    item = make_item(published=None)
    assert in_window(item, now - timedelta(days=1), now) is True


def test_filter_items_dedup():
    with tempfile.TemporaryDirectory() as d:
        dedup = SQLiteDeduplicator(db_path=str(Path(d) / "test.db"))
        items = [
            make_item(url="https://example.com/1", title="LLM news"),
            make_item(url="https://example.com/2", title="Agent news"),
        ]
        now = datetime.now(timezone.utc)
        result, _ = filter_items(items, dedup, start=None, end=now, per_source_window_days={"Habr": 1, "HuggingFace": None, "GitHub": None})
        # Оба новых и релевантных.
        assert len(result) == 2
        # Повторный запуск: дедуп их отсеет.
        result2, _ = filter_items(items, dedup, start=None, end=now, per_source_window_days={"Habr": 1, "HuggingFace": None, "GitHub": None})
        assert len(result2) == 0


def test_filter_items_per_source_cap():
    with tempfile.TemporaryDirectory() as d:
        dedup = SQLiteDeduplicator(db_path=str(Path(d) / "test.db"))
        now = datetime.now(timezone.utc)
        # 5 Habr-материалов, cap=10 -> остаются все 5.
        items5 = [make_item(url=f"https://example.com/h{i}", title="LLM news " + str(i)) for i in range(5)]
        result5, _ = filter_items(items5, dedup, start=None, end=now, per_source_window_days={"Habr": 1})
        assert len(result5) == 5
        # 15 материалов от одного источника, cap=10 -> остаются 10.
        items15 = [make_item(url=f"https://example.com/h{i}", title="LLM news " + str(i)) for i in range(15)]
        result15, _ = filter_items(items15, dedup, start=None, end=now, per_source_window_days={"Habr": 1})
        assert len(result15) == 10  # MAX_PER_SOURCE['Habr'] = 10
