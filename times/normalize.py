"""Нормализация URL: убираем utm и отслеживающие параметры."""

from __future__ import annotations

from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from urllib.parse import urlparse, parse_qs, urlencode, urlunparse

# Форматы дат, которые встречаются в источниках.
_DATE_FORMATS = [
    "%B %Y",            # "November 2026"
    "%B %d, %Y",        # "November 25, 2026"
    "%b %d, %Y",        # "Nov 9, 2026"
    "%B %d %Y",         # "November 25 2026"
    "%d %b %Y",         # "25 Nov 2026"
]


def parse_datetime(s: str):
    """Разбирает дату в various форматах. Возвращает aware datetime или None."""
    if not s:
        return None
    s = s.strip()
    # ISO 8601
    try:
        dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt
    except ValueError:
        pass
    # RFC 822 (RSS)
    try:
        dt = parsedate_to_datetime(s)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt
    except Exception:
        pass
    # Простые форматы
    for fmt in _DATE_FORMATS:
        try:
            dt = datetime.strptime(s, fmt)
            return dt.replace(tzinfo=timezone.utc)
        except ValueError:
            continue
    return None

# Параметры, которые убираем из URL.
TRACKING_PARAMS = {
    "utm_source", "utm_medium", "utm_campaign", "utm_term", "utm_content",
    "fbclid", "gclid", "mc_cid", "mc_eid", "ref", "referrer", "utm",
    "origin", "return_to", "source",
}


def strip_tracking(url: str) -> str:
    """Убирает из URL utm и другие отслеживающие параметры.

    Сохраняет путь, хэш, остальные параметры. Возвращает канонический URL.
    """
    if not url:
        return url
    parsed = urlparse(url)
    query = parse_qs(parsed.query, keep_blank_values=True)
    clean = {
        k: v for k, v in query.items()
        if k.lower() not in TRACKING_PARAMS
    }
    new_query = urlencode(clean, doseq=True) if clean else ""
    if new_query:
        return urlunparse(parsed._replace(query=new_query))
    return urlunparse(parsed._replace(query=""))


def normalize_title(title: str) -> str:
    """Очищает заголовок от лишних пробелов."""
    if not title:
        return ""
    return " ".join(title.split())
