"""Базовый fetcher: httpx + retry + user-agent."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import List, Optional

import httpx
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type,
)

from times.models import NewsItem


class BaseFetcher(ABC):
    """Базовый класс для всех fetcher'ов.

    Предоставляет:
      - httpx-клиент с таймаутом,
      - `_safe_request` с ретраями (экспоненциальный бэкoff),
      - стандартный интерфейс `fetch() -> List[NewsItem]`.
    """

    USER_AGENTS = [
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/118.0.0.0 Safari/537.36",
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
    ]

    def __init__(self, client: httpx.Client, timeout: float = 15.0) -> None:
        self.client = client
        self.timeout = timeout
        self.source_name = self.__class__.__name__.replace("Fetcher", "")

    @abstractmethod
    def fetch(self) -> List[NewsItem]:
        """Возвращает список NewsItem от этого источника."""
        raise NotImplementedError

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type((httpx.HTTPStatusError, httpx.RequestError)),
        reraise=True,
    )
    def _safe_request(
        self, url: str, params: Optional[dict] = None, headers: Optional[dict] = None
    ) -> httpx.Response:
        """HTTP-запрос с ретраями. Следит за редиректами."""
        request_headers = {
            "User-Agent": self.USER_AGENTS[0],
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "ru,en;q=0.9",
        }
        if headers:
            request_headers.update(headers)

        response = self.client.get(
            url, params=params, headers=request_headers, timeout=self.timeout, follow_redirects=True
        )
        response.raise_for_status()
        return response
