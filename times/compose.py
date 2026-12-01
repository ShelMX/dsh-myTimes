"""Compose: собирает финальный текст письма из ревью + статистики."""

from __future__ import annotations

from typing import Dict, List, Optional

from times.config import TOPIC_KEYWORDS, SOURCES


def _footer(date_str: str, stats: Dict, review_ready: bool) -> str:
    collected = stats.get("collected", 0)
    dedup_removed = stats.get("dedup_removed", 0)
    filter_removed = stats.get("filter_removed", 0)
    final = stats.get("final", 0)
    sources = ", ".join(SOURCES)
    filters = ", ".join(["LLM", "агенты", "harness", "память"])
    if not review_ready:
        return (
            f"\n---\n"
            f"Источники: {sources}\n"
            f"Фильтры: {filters}\n"
            f"Собрано: {collected} · отсеяно {dedup_removed + filter_removed} "
            f"(дедуп: {dedup_removed}, фильтры: {filter_removed})\n"
            f"(выпуск собран частично — анализ не завершён)\n"
        )
    return (
        f"\n---\n"
        f"Источники: {sources}\n"
        f"Фильтры: {filters}\n"
        f"Найдено: {final} новых · отсеяно {dedup_removed + filter_removed} "
        f"(дедуп: {dedup_removed}, фильтры: {filter_removed})\n"
    )


def _fallback_body(items: List[Dict]) -> str:
    """Запасной текст, если агент не написал ревью."""
    if not items:
        return (
            "Сегодня за сутки ничего нового не найдено.\n\n"
            "Причины пустоты: источники не дали новых материалов в заданном окне."
        )
    lines = []
    for i, item in enumerate(items, 1):
        lines.append(f"{i}. {item.get('title', '')}")
        src = item.get("source", "")
        date = item.get("published_at") or ""
        url = item.get("url", "")
        meta = ", ".join(x for x in (src, date, url) if x)
        lines.append(f"   {meta}")
        summary = item.get("content_md", "")
        if summary:
            lines.append(f"   {summary[:300]}")
        lines.append("")
    return "\n".join(lines)


def compose_issue(
    date_str: str,
    review_text: Optional[str],
    items: List[Dict],
    stats: Dict,
) -> str:
    """Возвращает полный текст письма."""
    header = f"Таймс — выпуск за {date_str}\n\n"
    review_ready = review_text is not None and review_text.strip()
    if review_ready:
        body = review_text.strip() + "\n"
    else:
        body = _fallback_body(items) + "\n"
    return header + body + _footer(date_str, stats, review_ready)
