"""Google AI (Research Blog): HTML, карточки a.glue-card--blog."""

from __future__ import annotations

from typing import List

from bs4 import BeautifulSoup

from times.fetchers.base import BaseFetcher
from times.models import NewsItem


class GoogleAIFetcher(BaseFetcher):
    """Собирает новости Google AI из исследовательского блога."""

    BASE_URL = "https://research.google/blog/"

    def fetch(self) -> List[NewsItem]:
        response = self._safe_request(self.BASE_URL)
        soup = BeautifulSoup(response.text, "html.parser")
        items: List[NewsItem] = []
        for a in soup.find_all("a", class_=lambda c: c and "glue-card--blog" in c):
            href = a.get("href") or ""
            if not href:
                continue
            title = a.find("span", class_=lambda c: c and "headline-6" in c)
            title = title.get_text(strip=True) if title else a.get_text(strip=True)
            date = a.find("p", class_=lambda c: c and "glue-card__eyebrow" in c)
            date = date.get_text(strip=True) if date else None
            items.append(NewsItem(
                id=href,
                url=self._abs(href),
                title=title,
                source="GoogleAI",
                source_type="html",
                published_at=date,
                content_md="",
            ))
        return items

    @staticmethod
    def _abs(href: str) -> str:
        if href.startswith("http"):
            return href
        if href.startswith("/"):
            return "https://research.google" + href
        return "https://research.google/" + href
