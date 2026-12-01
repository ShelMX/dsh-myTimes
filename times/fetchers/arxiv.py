"""ArXiv: Atom API, с фильтром по категориям и ключевым словам."""

from __future__ import annotations

from datetime import datetime
from typing import List

from bs4 import BeautifulSoup

from times.config import ARXIV_CATEGORIES, ARXIV_MAX_RESULTS, TOPIC_KEYWORDS
from times.fetchers.base import BaseFetcher
from times.models import NewsItem


class ArXivFetcher(BaseFetcher):
    """Собирает статьи с ArXiv через Atom API.

    Отбор: категории + ключевые слова; сортировка по дате подачи.
    """

    BASE_URL = "https://export.arxiv.org/api/query"

    def __init__(self, client, timeout=15.0, max_results=None, start=None, end=None):
        super().__init__(client, timeout=timeout)
        self.max_results = max_results or ARXIV_MAX_RESULTS
        self.start = start  # datetime или None
        self.end = end  # datetime или None

    def _build_query(self) -> str:
        cat = " OR ".join(f"cat:{c}" for c in ARXIV_CATEGORIES)
        kw = " OR ".join(f'all:"{k}"' for k in TOPIC_KEYWORDS)
        q = f"({cat}) AND ({kw})"
        # Окно по дате: submittedDate:[YYYYMMDD TO YYYYMMDD] (единственный рабочий формат API).
        if self.start is not None and self.end is not None:
            q += f" AND submittedDate:[{self.start.date().strftime('%Y%m%d')} TO {self.end.date().strftime('%Y%m%d')}]"
        return q

    def fetch(self) -> List[NewsItem]:
        params = {
            "search_query": self._build_query(),
            "sortBy": "submittedDate",
            "sortOrder": "descending",
            "max_results": self.max_results,
        }
        response = self._safe_request(self.BASE_URL, params=params)
        soup = BeautifulSoup(response.text, "xml")
        items: List[NewsItem] = []
        for entry in soup.find_all("entry"):
            title = entry.title.text.strip() if entry.title else ""
            url = entry.id.text.strip() if entry.id else ""
            summary = entry.summary.text.strip()[:500] if entry.summary else ""
            published = self._parse_published(entry)
            if url and title:
                items.append(NewsItem(
                    id=url,
                    url=url,
                    title=title,
                    source="ArXiv",
                    source_type="api",
                    published_at=published,
                    content_md=summary,
                ))
        return items

    @staticmethod
    def _parse_published(entry) -> str:
        try:
            published_str = entry.published.text.strip()
            return datetime.fromisoformat(published_str.replace("Z", "+00:00")).isoformat()
        except Exception:
            return ""
