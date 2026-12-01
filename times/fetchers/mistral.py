"""Mistral: новостная лента (HTML, article + data-title)."""

from __future__ import annotations

from typing import List

from bs4 import BeautifulSoup

from times.fetchers.base import BaseFetcher
from times.models import NewsItem

_MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def _looks_like_date(txt: str) -> bool:
    if any(m in txt for m in _MONTHS):
        return True
    return txt.isdigit() or (len(txt) == 10 and txt[4] == "-" and txt[7] == "-")


def _get_date(art) -> str:
    for el in art.find_all(["span", "p", "div"]):
        txt = el.get_text(strip=True)
        if txt and len(txt) < 30 and _looks_like_date(txt):
            return txt
    return ""


class MistralFetcher(BaseFetcher):
    """Собирает новости Mistral из новостной ленты."""

    BASE_URL = "https://mistral.ai/news"

    def fetch(self) -> List[NewsItem]:
        response = self._safe_request(self.BASE_URL)
        soup = BeautifulSoup(response.text, "html.parser")
        items: List[NewsItem] = []
        for art in soup.find_all("article"):
            a = art.find("a", href=True)
            if not a:
                continue
            title = art.get("data-title") or a.get_text(strip=True)
            if not title:
                continue
            published = _get_date(art)
            items.append(NewsItem(
                id=a["href"],
                url=self._abs(a["href"]),
                title=title,
                source="Mistral",
                source_type="html",
                published_at=published or None,
                content_md="",
            ))
        return items

    @staticmethod
    def _abs(href: str) -> str:
        if href.startswith("http"):
            return href
        if href.startswith("/"):
            return "https://mistral.ai" + href
        return "https://mistral.ai/" + href
