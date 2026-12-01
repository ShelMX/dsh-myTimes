"""Конфигурация «Таймс».

Все настройки — здесь. Значения берутся из переменных окружения, чтобы плагин
(или любой вызов CLI) мог передать их явно:

    TIMES_DATA_DIR            — каталог данных (handoff, dedup.db, mail_log), обязателен для работы
    TIMES_RECIPIENT           — получатель письма (нужен для smtp/brevo-api)
    TIMES_RATE_LIMIT_SECONDS  — минимум секунд между отправками (по умолчанию 3600)
    TIMES_EMAIL_PROVIDER      — smtp | brevo-api | webhook | none
    TIMES_TIMEZONE            — IANA-таймзона для дат (по умолчанию системная)
    TIMES_SOURCES             — список источников через запятую (по умолчанию — все)
    TIMES_TOPIC_KEYWORDS      — ключевые слова через запятую (по умолчанию — встроенные)
    TIMES_WINDOW_HOURS        — окно сбора в часах (по умолчанию 24)
    TIMES_ENV_PATH            — путь к .env для запасных кредов (по умолчанию ./.env)

Секреты (SMTP/Brevo/webhook) не хранятся здесь и не передаются через конфиг —
они читаются deliver.py из переменных окружения провайдера:

    SMTP_HOST / SMTP_PORT / SMTP_LOGIN / SMTP_PASSWORD / SMTP_SENDER_EMAIL
    BREVO_API_KEY / BREVO_SENDER_EMAIL
    TIMES_WEBHOOK_URL / TIMES_WEBHOOK_AUTH_HEADER
"""

from __future__ import annotations

import os
from pathlib import Path

# --- Каталог данных (handoff, dedup.db, mail_log) ---
# Плагин всегда задаёт TIMES_DATA_DIR; для прямого запуска CLI — ./times-data.
DATA_DIR = Path(os.environ.get("TIMES_DATA_DIR", "times-data")).expanduser().resolve()
LOGS_DIR = DATA_DIR / "logs"

# --- Получатель ---
# Без значения письма не отправляются (deliver вернёт False с понятной причиной).
RECIPIENT = os.environ.get("TIMES_RECIPIENT", "")

# Путь к .env для запасных кредов (используется только если переменные окружения не заданы).
ENV_PATH = Path(os.environ.get("TIMES_ENV_PATH", ".env")).expanduser().resolve()

# Лимит отправки, секунд.
#   3600 — продакшн (1 письмо/час)
#   300  — тестирование (1 письмо/5 мин)
RATE_LIMIT_SECONDS = int(os.environ.get("TIMES_RATE_LIMIT_SECONDS", "3600"))

# Провайдер доставки: smtp | brevo-api | webhook | none
EMAIL_PROVIDER = os.environ.get("TIMES_EMAIL_PROVIDER", "smtp").strip().lower() or "smtp"

# Таймзона для вычисления даты (IANA). Пустое значение — системная.
TIMEZONE = os.environ.get("TIMES_TIMEZONE", "").strip()

# --- Темы (фильтры) ---
# Ключевые слова для релевантности (рус/анг).
_DEFAULT_TOPIC_KEYWORDS = [
    # LLM
    "llm", "large language model", "language model", "fine-tuning",
    "inference", "transformer", "gpt", "claude", "gemini", "llama", "qwen",
    "deepseek", "mistral", "openai", "anthropic", "google ai", "deepmind",
    # Агенты
    "agent", "agents", "agentic", "multi-agent", "harness",
    "orchestrat", "tool use", "tool-use", "long-term memory",
    "memory", "retrieval", "rag", "planning",
    # AI в целом
    "artificial intelligence", "ai", "machine learning", "deep learning",
    "neural network", "foundation model", "diffusion",
]
_env_topics = os.environ.get("TIMES_TOPIC_KEYWORDS", "").strip()
TOPIC_KEYWORDS = [k.strip().lower() for k in _env_topics.split(",") if k.strip()] or _DEFAULT_TOPIC_KEYWORDS

# --- Окно сбора (по умолчанию: последние 24 часа) ---
DEFAULT_WINDOW_HOURS = int(os.environ.get("TIMES_WINDOW_HOURS", "24"))

# Максимальное количество материалов от одного источника в кандидатах.
MAX_PER_SOURCE = {
    "HuggingFace": 10,
    "Habr": 10,
    "TProger": 8,
    "GitHub": 8,
    "OpenAI": 8,
    "DeepMind": 5,
    "Anthropic": 5,
    "GoogleAI": 5,
    "Mistral": 5,
    "ArXiv": 10,
}

# Окно в днях по источнику (None — без окна, используется дедуп).
SOURCE_WINDOW_DAYS = {
    "Habr": 1,
    "TProger": 1,
    "OpenAI": 1,
    "ArXiv": 1,
    "DeepMind": 7,
    "Anthropic": 7,
    "GoogleAI": 7,
    "Mistral": 7,
    "GitHub": None,
    "HuggingFace": None,
}

# --- Источники (реестр) ---
_DEFAULT_SOURCES = [
    "Habr",
    "TProger",
    "ArXiv",
    "GitHub",
    "HuggingFace",
    "OpenAI",
    "DeepMind",
    "Anthropic",
    "GoogleAI",
    "Mistral",
]
_env_sources = os.environ.get("TIMES_SOURCES", "").strip()
SOURCES = [s.strip() for s in _env_sources.split(",") if s.strip()] or _DEFAULT_SOURCES

# --- GitHub ---
GITHUB_LANGUAGE = os.environ.get("TIMES_GITHUB_LANGUAGE", "python")

# --- Hugging Face ---
HF_TOP_N = 50

# --- ArXiv ---
ARXIV_CATEGORIES = ["cs.LG", "cs.CL", "cs.AI"]
ARXIV_MAX_RESULTS = 50


def ensure_dirs() -> None:
    """Создать каталоги data/ и logs/, если их нет."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
