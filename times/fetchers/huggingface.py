"""Hugging Face: топ моделей по скачиваниям через API."""

from __future__ import annotations

from typing import List

from times.config import HF_TOP_N
from times.fetchers.base import BaseFetcher
from times.models import NewsItem


class HuggingFaceFetcher(BaseFetcher):
    """Собирает топовые модели HF по количеству скачиваний.

    Отбор по популярности (downloads), а не по дате: API не отдаёт
    дневные скачивания, только общие. Свежесть фильтруется дальше
    (последнее обновление / теги) или агентом.
    """

    API_URL = "https://huggingface.co/api/models"

    def __init__(self, client, timeout=15.0, top_n=None):
        super().__init__(client, timeout=timeout)
        self.top_n = top_n or HF_TOP_N

    def fetch(self) -> List[NewsItem]:
        params = {"sort": "downloads", "limit": self.top_n}
        response = self._safe_request(self.API_URL, params=params)
        data = response.json()
        items: List[NewsItem] = []
        for m in data:
            model_id = m.get("id", "")
            if not model_id:
                continue
            tags = m.get("tags") or []
            items.append(NewsItem(
                id=model_id,
                url=f"https://huggingface.co/{model_id}",
                title=model_id,
                source="HuggingFace",
                source_type="api",
                published_at=m.get("last_updated"),
                content_md=", ".join(tags),
                popularity={
                    "downloads": m.get("downloads"),
                    "likes": m.get("likes"),
                },
            ))
        return items
