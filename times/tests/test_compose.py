"""Тесты compose.py."""

from __future__ import annotations

from times.compose import compose_issue


def test_compose_with_review():
    review = "1. Some title\n   Source · date · url\n   Annotation.\n"
    issue = compose_issue("2026-11-27", review, [], {"collected": 10, "dedup_removed": 3, "filter_removed": 7})
    assert "Таймс — выпуск за 2026-11-27" in issue
    assert "Some title" in issue
    assert "Источники:" in issue
    assert "Найдено: 0 новых" in issue or "Найдено" in issue


def test_compose_without_review_fallback_list():
    items = [
        {"title": "Title A", "source": "Habr", "published_at": "2026-11-27", "url": "https://a", "content_md": "text a"},
        {"title": "Title B", "source": "TProger", "published_at": "2026-11-27", "url": "https://b", "content_md": "text b"},
    ]
    issue = compose_issue("2026-11-27", None, items, {"collected": 2, "dedup_removed": 0, "filter_removed": 0})
    assert "Title A" in issue
    assert "Title B" in issue
    assert "анализ не завершён" in issue  # footer for partial review


def test_compose_empty_day():
    issue = compose_issue("2026-11-27", None, [], {"collected": 5, "dedup_removed": 2, "filter_removed": 3})
    assert "ничего нового не найдено" in issue


def test_compose_footer_present():
    issue = compose_issue("2026-11-27", "review", [], {"collected": 1, "dedup_removed": 1, "filter_removed": 1})
    assert "Фильтры:" in issue
    assert "Источники:" in issue
