"""Модель данных «Таймс»."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Optional


@dataclass
class NewsItem:
    """Один материал, собранный из источника."""

    id: str
    url: str
    title: str
    source: str
    source_type: str
    published_at: Optional[str] = None
    content_md: str = ""
    popularity: dict = field(default_factory=dict)
    is_secondary: bool = False

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "url": self.url,
            "title": self.title,
            "source": self.source,
            "source_type": self.source_type,
            "published_at": self.published_at,
            "content_md": self.content_md,
            "popularity": self.popularity,
            "is_secondary": self.is_secondary,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "NewsItem":
        return cls(
            id=d.get("id", ""),
            url=d.get("url", ""),
            title=d.get("title", ""),
            source=d.get("source", ""),
            source_type=d.get("source_type", ""),
            published_at=d.get("published_at"),
            content_md=d.get("content_md", ""),
            popularity=d.get("popularity", {}),
            is_secondary=d.get("is_secondary", False),
        )
