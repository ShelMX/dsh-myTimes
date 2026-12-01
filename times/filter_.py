"""Фильтрация: дедуп + релевантность по темам + окно по времени.

Окно по времени задаётся пер-источник (см. config.SOURCE_WINDOW_DAYS):
  - новостные фиды (RSS/API) — 1 день;
  - «витрина» блогов (HTML-списки) — 7 дней (посты живут в списке дольше);
  - источники популярности (GitHub, HF) — без окна (опираемся на дедуп).

Релевантность — по ключевым словам (детерминированно).
Если даты нет — материал прощается.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import List, Optional

from times.config import TOPIC_KEYWORDS, SOURCE_WINDOW_DAYS, MAX_PER_SOURCE
from times.dedup import SQLiteDeduplicator
from times.models import NewsItem
from times.normalize import parse_datetime

# Для источников «популярности» дедуп — скользящее окно (не постоянная).
POPULARITY_SOURCES = {"GitHub", "HuggingFace"}
POPULARITY_TTL_DAYS = 14

# Порог релевантности: хотя бы 1 ключ в заголовке или 2+ в тексте.
TITLE_MATCH_COUNT = 1
CONTENT_MATCH_COUNT = 2


def _keyword_count(text: str, keywords: List[str]) -> int:
    t = (text or "").lower()
    return sum(1 for kw in keywords if kw and kw.lower() in t)


def is_relevant(item: NewsItem, keywords: List[str]) -> bool:
    """Проверяет релевантность материала темам."""
    title_count = _keyword_count(item.title, keywords)
    if title_count >= TITLE_MATCH_COUNT:
        return True
    content_count = _keyword_count(item.content_md, keywords)
    return content_count >= CONTENT_MATCH_COUNT


def in_window(item: NewsItem, start: Optional[datetime], end: Optional[datetime], require_date: bool = False) -> bool:
    """Материал в окне времени.

    require_date — для явного (тестового) окна: материал без даты отсеиваем,
    т.к. в окно его не можно проверить. Для daily-режима (окна по источникам)
    dateless-источники (GitHub, HuggingFace) пропускаются.
    """
    if start is None and end is None:
        return True
    if not item.published_at:
        return not require_date
    dt = parse_datetime(item.published_at)
    if dt is None:
        return not require_date
    if start is not None and dt < start:
        return False
    if end is not None and dt > end:
        return False
    return True


def filter_items(
    items: List[NewsItem],
    dedup: SQLiteDeduplicator,
    start: Optional[datetime] = None,
    end: Optional[datetime] = None,
    keywords: List[str] = None,
    per_source_window_days: Optional[dict] = None,
) -> List[NewsItem]:
    """Применяет дедуп + релевантность + окно. Возвращает отфильтрованные.

    Если per_source_window_days задан, окно считается для каждого источника
    отдельно: start_i = end - window_days[source]. В противном случае
    используется общее (start, end).
    """
    keywords = keywords or TOPIC_KEYWORDS
    result: List[NewsItem] = []
    new_urls: List[str] = []
    per_source_count: dict = {}
    seen_in_run: set = set()
    dedup_removed = 0
    filter_removed = 0
    # Явное глобальное окно (тест) => без даты не проходим; daily-режим => проходим.
    require_date = per_source_window_days is None
    for item in items:
        # Дедуп внутри одного прогона (одинаковый URL в списке источников).
        if item.url in seen_in_run:
            filter_removed += 1
            continue
        ttl = POPULARITY_TTL_DAYS if item.source in POPULARITY_SOURCES else None
        if not dedup.is_new(item.url, max_age_days=ttl):
            dedup_removed += 1
            continue
        if not is_relevant(item, keywords):
            filter_removed += 1
            continue
        if per_source_window_days is not None:
            wd = per_source_window_days.get(item.source)
            s = (end - timedelta(days=wd)) if (wd is not None and end is not None) else None
        else:
            s = start
        if not in_window(item, s, end, require_date=require_date):
            filter_removed += 1
            continue
        # Ограничение по количеству от одного источника (считаем только прошедшие окно).
        cap = MAX_PER_SOURCE.get(item.source)
        if cap is not None:
            per_source_count[item.source] = per_source_count.get(item.source, 0) + 1
            if per_source_count[item.source] > cap:
                filter_removed += 1
                continue
        seen_in_run.add(item.url)
        result.append(item)
        new_urls.append(item.url)
    if new_urls:
        dedup.mark_seen(new_urls)
    stats = {
        "collected": len(items),
        "dedup_removed": dedup_removed,
        "filter_removed": filter_removed,
        "final": len(result),
    }
    return result, stats
