"""Enrich: подтягивает полные тексты материалов, у которых он ещё нет."""

from __future__ import annotations

from typing import List, Optional

import httpx
from bs4 import BeautifulSoup

from times.models import NewsItem

# Минимальная длина существующего текста, при которой текст не подтягиваем.
MIN_EXISTING_LEN = 500
# Максимальная длина текста, которую сохраняем (ограничивает размер handoff).
# 500 символов — достаточно для аннотации; держит handoff в пределах агентного контекста.
MAX_CONTENT_LEN = 500
# Таймаут на fetch одной страницы.
FETCH_TIMEOUT = 20.0

# Тег/классы, которые убираем при извлечении текста.
REMOVE_TAGS = ["script", "style", "noscript", "nav", "footer", "header", "form", "iframe", "svg"]


class Enricher:
    def __init__(self, client: Optional[httpx.Client] = None) -> None:
        self.client = client or httpx.Client()

    def enrich(self, items: List[NewsItem]) -> List[NewsItem]:
        """Подтягивает полные тексты и обрезает каждый до MAX_CONTENT_LEN."""
        for item in items:
            if len(item.content_md or "") < MIN_EXISTING_LEN:
                text = self._fetch_text(item.url)
                if text:
                    item.content_md = text
            # Всегда обрезаем до MAX_CONTENT_LEN, чтобы handoff не раздувался.
            if item.content_md and len(item.content_md) > MAX_CONTENT_LEN:
                item.content_md = item.content_md[:MAX_CONTENT_LEN]
        return items

    def _fetch_text(self, url: str) -> str:
        try:
            response = self.client.get(
                url,
                timeout=FETCH_TIMEOUT,
                follow_redirects=True,
                headers={
                    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
                    "Accept-Language": "ru,en;q=0.9",
                },
            )
            response.raise_for_status()
            return self._extract_text(response.text)
        except Exception as e:
            print(f"[!] Enrich fetch failed for {url}: {e}")
            return ""

    @staticmethod
    def _extract_text(html: str) -> str:
        soup = BeautifulSoup(html, "html.parser")
        for tag in REMOVE_TAGS:
            for el in soup.find_all(tag):
                el.decompose()

        # Предпочитаем <article>, иначе <main>, иначе <body>.
        article = soup.find("article") or soup.find("main")
        root = article or soup.body or soup

        # Берём только текстовые узлы, которые выглядят как контент.
        parts = []
        for el in root.find_all(["h1", "h2", "h3", "h4", "p", "li", "blockquote"]):
            text = el.get_text(" ", strip=True)
            if text:
                parts.append(text)

        text = "\n\n".join(parts)
        # Очистка: уберём дублирование пустых строк и упрощём пробелы.
        lines = [line.strip() for line in text.splitlines()]
        lines = [line for line in lines if line]
        text = "\n".join(lines)
        return text[:MAX_CONTENT_LEN]
