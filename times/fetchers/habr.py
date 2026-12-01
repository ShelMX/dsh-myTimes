"""Habr: RSS-поиск по ключевым словам."""

from __future__ import annotations

from typing import List

from bs4 import BeautifulSoup

from times.fetchers.base import BaseFetcher
from times.models import NewsItem


class HabrFetcher(BaseFetcher):
    """Собирает статьи с Habr по ключевым словам через RSS."""

    RSS_TEMPLATE = "https://habr.com/ru/rss/search/?q={keyword}"

    def __init__(self, client, timeout=15.0, keywords=None):
        super().__init__(client, timeout=timeout)
        self.keywords = keywords or ["AI", "LLM", "агенты"]

    def fetch(self) -> List[NewsItem]:
        all_items: List[NewsItem] = []
        for kw in self.keywords:
            try:
                all_items.extend(self._fetch_rss(kw))
            except Exception as e:  # ошибка одного ключевого слова не роняет источник
                print(f"[!] HabrFetcher error for '{kw}': {e}")
        return self._deduplicate(all_items)

    def _fetch_rss(self, keyword: str) -> List[NewsItem]:
        url = self.RSS_TEMPLATE.format(keyword=keyword)
        response = self._safe_request(url)
        soup = BeautifulSoup(response.text, "xml")
        items: List[NewsItem] = []
        for entry in soup.find_all("item"):
            title = entry.title.text.strip() if entry.title else "No Title"
            link = entry.link.text.strip() if entry.link else ""
            desc = entry.description.text.strip() if entry.description else ""
            pub_date = entry.pubDate.text if entry.pubDate else ""
            if link:
                items.append(NewsItem(
                    id=link,
                    url=link,
                    title=title,
                    source="Habr",
                    source_type="rss",
                    published_at=pub_date,
                    content_md=desc,
                ))
        return items

    def _deduplicate(self, items: List[NewsItem]) -> List[NewsItem]:
        seen = set()
        unique = []
        for item in items:
            if item.url not in seen:
                seen.add(item.url)
                unique.append(item)
        return unique
