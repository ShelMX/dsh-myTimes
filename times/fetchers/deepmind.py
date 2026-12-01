"""DeepMind: блог (HTML, карточки article.card)."""

from __future__ import annotations

from typing import List

from bs4 import BeautifulSoup

from times.fetchers.base import BaseFetcher
from times.models import NewsItem


class DeepMindFetcher(BaseFetcher):
    """Собирает новости DeepMind из блога."""

    BASE_URL = "https://deepmind.com/blog"

    def fetch(self) -> List[NewsItem]:
        response = self._safe_request(self.BASE_URL)
        soup = BeautifulSoup(response.text, "html.parser")
        items: List[NewsItem] = []
        for art in soup.find_all("article", class_=lambda c: c and "card" in c):
            a = art.find("a", class_="card__overlay-link") or art.find("a")
            if not a or not a.get("href"):
                continue
            title = art.find("h3", class_="card__title")
            title = title.get_text(strip=True) if title else a.get_text(strip=True)
            time = art.find("time")
            published = time.get_text(strip=True) if time else None
            items.append(NewsItem(
                id=a["href"],
                url=self._abs(a["href"]),
                title=title,
                source="DeepMind",
                source_type="html",
                published_at=published,
                content_md="",
            ))
        return items

    @staticmethod
    def _abs(href: str) -> str:
        if href.startswith("http"):
            return href
        if href.startswith("/"):
            return "https://deepmind.com" + href
        return "https://deepmind.com/" + href
