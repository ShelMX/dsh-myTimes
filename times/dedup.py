"""Дедупликация по URL через SQLite.

Поддерживает два режима:
  - постоянная дедупликация (max_age_days=None) — для новостных источников;
  - скользящее окно (max_age_days=N) — для источников «популярности» (GitHub, HF),
    где один и тот же репозиторий/модель может снова попасть в топ.
"""

from __future__ import annotations

import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import List, Optional

from times.config import DATA_DIR


class SQLiteDeduplicator:
    def __init__(self, db_path: Optional[str] = None) -> None:
        self.db_path = Path(db_path) if db_path else DATA_DIR / "dedup.db"
        self._init_db()

    def _init_db(self) -> None:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS seen_urls (
                    url TEXT PRIMARY KEY,
                    seen_at TEXT NOT NULL
                )
                """
            )
            conn.commit()

    @staticmethod
    def _now() -> str:
        return datetime.now(timezone.utc).isoformat()

    def is_new(self, url: str, max_age_days: Optional[int] = None) -> bool:
        """Возвращает True, если URL новый (или старше окна)."""
        with sqlite3.connect(self.db_path) as conn:
            cur = conn.execute("SELECT seen_at FROM seen_urls WHERE url = ?", (url,))
            row = cur.fetchone()
            if row is None:
                return True
            seen_at = row[0]
            if max_age_days is None:
                return False
            try:
                seen_dt = datetime.fromisoformat(seen_at)
                if seen_dt.tzinfo is None:
                    seen_dt = seen_dt.replace(tzinfo=timezone.utc)
                age = datetime.now(timezone.utc) - seen_dt
                return age > timedelta(days=max_age_days)
            except Exception:
                # Если дата битая — считаем новым (чтобы не терять материал).
                return True

    def mark_seen(self, urls: List[str]) -> None:
        """Отметляет URL как просмотренные."""
        now = self._now()
        with sqlite3.connect(self.db_path) as conn:
            conn.executemany(
                "INSERT OR REPLACE INTO seen_urls (url, seen_at) VALUES (?, ?)",
                [(u, now) for u in urls],
            )
            conn.commit()

    def count(self) -> int:
        with sqlite3.connect(self.db_path) as conn:
            cur = conn.execute("SELECT COUNT(*) FROM seen_urls")
            return cur.fetchone()[0]
