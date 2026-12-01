"""Anthropic: новостная лента (HTML, ссылки /news/<slug>)."""

from __future__ import annotations

from typing import List

from bs4 import BeautifulSoup

from times.fetchers.base import BaseFetcher
from times.models import NewsItem


class AnthropicFetcher(BaseFetcher):
    """Собирает новости Anthropic из новостной ленты.

    Структура — JS-SPA; парсим ссылки `/news/<slug>` с заголовком в тексте.
    Дата извлекается best-effort (если не найдена — None).
    """

    BASE_URL = "https://www.anthropic.com/news"
    # Категорные страницы, которые не являются статьями.
    CATEGORY_SLUGS = {
        "announcements", "features", "policy", "partnerships", "careers",
        "about", "trust", "security", "news",
    }

    def fetch(self) -> List[NewsItem]:
        response = self._safe_request(self.BASE_URL)
        soup = BeautifulSoup(response.text, "html.parser")
        items: List[NewsItem] = []
        seen = set()
        for a in soup.find_all("a", href=True):
            href = a.get("href") or ""
            if not href.startswith("/news/"):
                continue
            slug = href[len("/news/"):].strip("/")
            if slug in self.CATEGORY_SLUGS or not slug:
                continue
            title = a.get_text(strip=True)
            if not title:
                continue
            if slug in seen:
                continue
            seen.add(slug)
            published = self._get_date(a)
            items.append(NewsItem(
                id=href,
                url=self._abs(href),
                title=title,
                source="Anthropic",
                source_type="html",
                published_at=published,
                content_md="",
            ))
        return items

    @staticmethod
    def _get_date(anchor) -> str:
        # Ищем ближайший <time> в родительском блоке.
        node = anchor
        while node is not None:
            t = node.find("time") if hasattr(node, "find") else None
            if t is not None:
                return t.get_text(strip=True)
            node = node.parent
        return None

    @staticmethod
    def _abs(href: str) -> str:
        if href.startswith("http"):
            return href
        if href.startswith("/"):
            return "https://www.anthropic.com" + href
        return "https://www.anthropic.com/" + href
