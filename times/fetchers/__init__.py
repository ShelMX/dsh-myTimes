"""Реестр fetcher'ов.

`build_fetchers(client)` возвращает список fetcher'ов, заданных в config.SOURCES.
"""

from __future__ import annotations

from typing import List

import httpx

from times.config import SOURCES
from times.fetchers.habr import HabrFetcher
from times.fetchers.tproger import TProgerFetcher
from times.fetchers.arxiv import ArXivFetcher
from times.fetchers.github import GitHubTrendingFetcher
from times.fetchers.huggingface import HuggingFaceFetcher
from times.fetchers.openai import OpenAIFetcher
from times.fetchers.deepmind import DeepMindFetcher
from times.fetchers.anthropic import AnthropicFetcher
from times.fetchers.google import GoogleAIFetcher
from times.fetchers.mistral import MistralFetcher

# Имя источника -> конструктор.
# Большинство конструкторов (client, timeout). ArXiv дополнительно принимает
# окно (start, end) — оно передётся через keyword-аргумент.
_REGISTRY = {
    "Habr": lambda c, t: HabrFetcher(c, timeout=t),
    "TProger": lambda c, t: TProgerFetcher(c, timeout=t),
    "ArXiv": lambda c, t, start, end: ArXivFetcher(c, timeout=t, start=start, end=end),
    "GitHub": lambda c, t: GitHubTrendingFetcher(c, timeout=t),
    "HuggingFace": lambda c, t: HuggingFaceFetcher(c, timeout=t),
    "OpenAI": lambda c, t: OpenAIFetcher(c, timeout=t),
    "DeepMind": lambda c, t: DeepMindFetcher(c, timeout=t),
    "Anthropic": lambda c, t: AnthropicFetcher(c, timeout=t),
    "GoogleAI": lambda c, t: GoogleAIFetcher(c, timeout=t),
    "Mistral": lambda c, t: MistralFetcher(c, timeout=t),
}


def build_fetchers(client: httpx.Client, timeout: float = 15.0, sources=None, window=None) -> List:
    """Создаёт fetcher'ы для заданных источников.

    window — кортеж (start, end) (datetime или None); передаётся ArXiv для
    ограничения запроса по дате (нужно для исторических прогонов).
    """
    sources = sources or SOURCES
    fetchers = []
    start, end = (window or (None, None))
    for name in sources:
        ctor = _REGISTRY.get(name)
        if ctor is None:
            print(f"[!] Unknown source: {name}")
            continue
        if name == "ArXiv":
            fetchers.append(ctor(client, timeout, start=start, end=end))
        else:
            fetchers.append(ctor(client, timeout))
    return fetchers
