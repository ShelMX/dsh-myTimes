"""tProger.ru: RSS-фид."""

from __future__ import annotations

from typing import List

from bs4 import BeautifulSoup

from times.fetchers.base import BaseFetcher
from times.models import NewsItem


class TProgerFetcher(BaseFetcher):
    """Собирает статьи с tProger.ru через RSS-фид."""

    RSS_URL = "https://tproger.ru/feed"

    def fetch(self) -> List[NewsItem]:
        response = self._safe_request(self.RSS_URL)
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
                    source="TProger",
                    source_type="rss",
                    published_at=pub_date,
                    content_md=desc,
                ))
        return items
