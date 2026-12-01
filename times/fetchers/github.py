"""GitHub Trending: топ репозиториев дня (по популярности)."""

from __future__ import annotations

from typing import List, Optional

from bs4 import BeautifulSoup

from times.config import GITHUB_LANGUAGE
from times.fetchers.base import BaseFetcher
from times.models import NewsItem


class GitHubTrendingFetcher(BaseFetcher):
    """Собирает топ репозиториев GitHub Trending за день.

    Тренд-страница — это уже «популярность дня» (рост звёзд/активности).
    Парсим `article.Box-row`: название, URL, звёзды, язык.
    """

    BASE_URL = "https://github.com/trending"

    def __init__(self, client, timeout=15.0, language=None):
        super().__init__(client, timeout=timeout)
        self.language = language or GITHUB_LANGUAGE

    def fetch(self) -> List[NewsItem]:
        params = {"language": self.language}
        response = self._safe_request(self.BASE_URL, params=params)
        soup = BeautifulSoup(response.text, "html.parser")
        items: List[NewsItem] = []
        for row in soup.find_all("article", class_="Box-row"):
            h2 = row.find("h2")
            if not h2:
                continue
            a = h2.find("a")
            if not a or not a.get("href"):
                continue
            repo_path = a["href"].lstrip("/")
            title = a.get_text(strip=True)
            stars = self._get_number(row, "stargazers")
            forks = self._get_number(row, "forks")
            language = self._get_language(row)
            items.append(NewsItem(
                id=f"https://github.com/{repo_path}",
                url=f"https://github.com/{repo_path}",
                title=title,
                source="GitHub",
                source_type="html",
                content_md="",
                popularity={
                    "stars": stars,
                    "forks": forks,
                    "language": language,
                },
            ))
        return items

    @staticmethod
    def _get_number(row, kind: str) -> Optional[int]:
        for a in row.find_all("a", href=True):
            if f"/{kind}" in a["href"]:
                text = a.get_text(strip=True)
                return int(text.replace(",", "")) if text.isdigit() or "," in text else None
        return None

    @staticmethod
    def _get_language(row) -> Optional[str]:
        # Язык в строке — span с классами d-inline-block / ml-0 рядом со статистикой.
        for span in row.find_all("span", class_=lambda c: c and any("d-inline-block" in x for x in c)):
            text = span.get_text(strip=True)
            if text and len(text) < 30 and not any(ch.isdigit() for ch in text):
                return text
        return None
