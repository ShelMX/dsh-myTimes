"""Конвейер «Таймс»: CLI для машинных стадий.

Использование (из каталога пакета или с PYTHONPATH=<каталог пакета>):
    python3 -m times.pipeline collect  --date 2026-11-27
    python3 -m times.pipeline filter   --date 2026-11-27
    python3 -m times.pipeline enrich   --date 2026-11-27
    python3 -m times.pipeline compose  --date 2026-11-27
    python3 -m times.pipeline deliver  --date 2026-11-27
    python3 -m times.pipeline run      --date 2026-11-27   # collect+filter+enrich

Для тестовых периодов: --start 2026-11-01 --end 2026-11-10
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

try:
    from zoneinfo import ZoneInfo
except ImportError:  # Python < 3.9 — системная зона
    ZoneInfo = None

import httpx

from times import config
from times.fetchers import build_fetchers
from times.models import NewsItem
from times.dedup import SQLiteDeduplicator
from times.filter_ import filter_items
from times.enrich import Enricher
from times.compose import compose_issue
from times.deliver import deliver_issue
from times.normalize import strip_tracking, normalize_title


def _today() -> str:
    tz = config.TIMEZONE
    if tz and ZoneInfo is not None:
        try:
            return datetime.now(ZoneInfo(tz)).strftime("%Y-%m-%d")
        except Exception:
            pass
    return datetime.now().strftime("%Y-%m-%d")


def _date_dir(date_str: str) -> Path:
    config.ensure_dirs()
    d = config.DATA_DIR / date_str
    d.mkdir(parents=True, exist_ok=True)
    return d


def _load_json(path: Path) -> Any:
    if not path.exists():
        return None
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _save_json(path: Path, data: Any) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    tmp.rename(path)  # атомарная запись


def _update_state(date_dir: Path, **kwargs) -> None:
    state_path = date_dir / "state.json"
    state = _load_json(state_path) or {}
    state.update(kwargs)
    _save_json(state_path, state)


def _parse_date(s: Optional[str]) -> Optional[datetime]:
    if not s:
        return None
    # Поддерживаем "YYYY-MM-DD" и ISO datetime.
    try:
        dt = datetime.fromisoformat(s)
    except ValueError:
        return None
    # Приводим к UTC: наивные даты считаем UTC, чтобы сопоставлять с aware-датами.
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


def stage_collect(date_str: str, start: Optional[datetime], end: Optional[datetime], sources=None) -> None:
    date_dir = _date_dir(date_str)
    client = httpx.Client()
    fetchers = build_fetchers(client, sources=sources, window=(start, end))
    collected: List[NewsItem] = []
    per_source: List[Dict[str, Any]] = []
    for f in fetchers:
        try:
            items = f.fetch()
            collected.extend(items)
            per_source.append({"source": f.source_name, "count": len(items), "status": "ok"})
            print(f"[collect] {f.source_name}: {len(items)} items")
        except Exception as e:
            per_source.append({"source": f.source_name, "count": 0, "status": "error", "error": str(e)})
            print(f"[collect] {f.source_name}: ERROR {e}")
    client.close()

    for item in collected:
        item.url = strip_tracking(item.url)
        item.title = normalize_title(item.title)

    data = {
        "date": date_str,
        "window": {"start": start.isoformat() if start else None, "end": end.isoformat() if end else None},
        "sources_checked": [f.source_name for f in fetchers],
        "stats": {"collected": len(collected), "per_source": per_source},
        "items": [i.to_dict() for i in collected],
    }
    _save_json(date_dir / "01_collected.json", data)
    _update_state(
        date_dir,
        started_at=datetime.now(timezone.utc).isoformat(),
        stage="collect",
        stats={"collected": len(collected), "per_source": per_source},
    )
    print(f"[collect] wrote {date_dir / '01_collected.json'} ({len(collected)} items)")


def stage_filter(
    date_str: str,
    start: Optional[datetime],
    end: Optional[datetime],
    explicit_window: bool = False,
) -> None:
    date_dir = _date_dir(date_str)
    raw = _load_json(date_dir / "01_collected.json")
    if raw is None:
        print("[filter] 01_collected.json not found")
        return
    items = [NewsItem.from_dict(d) for d in raw.get("items", [])]
    dedup = SQLiteDeduplicator()
    if explicit_window:
        filtered, stats = filter_items(items, dedup, start, end)
    else:
        now = datetime.now(timezone.utc)
        filtered, stats = filter_items(
            items, dedup, start=None, end=now, per_source_window_days=config.SOURCE_WINDOW_DAYS
        )
    data = {
        "date": date_str,
        "window": raw.get("window"),
        "stats": stats,
        "items": [i.to_dict() for i in filtered],
    }
    _save_json(date_dir / "02_filtered.json", data)
    _update_state(date_dir, stage="filter", stats=data["stats"])
    print(f"[filter] wrote {date_dir / '02_filtered.json'} ({len(filtered)} items)")


def stage_enrich(date_str: str) -> None:
    date_dir = _date_dir(date_str)
    raw = _load_json(date_dir / "02_filtered.json")
    if raw is None:
        print("[enrich] 02_filtered.json not found")
        return
    items = [NewsItem.from_dict(d) for d in raw.get("items", [])]
    enricher = Enricher()
    enriched = enricher.enrich(items)
    data = {
        "date": date_str,
        "stats": raw.get("stats"),
        "items": [i.to_dict() for i in enriched],
    }
    _save_json(date_dir / "03_review_input.json", data)
    _update_state(date_dir, stage="enrich")
    print(f"[enrich] wrote {date_dir / '03_review_input.json'} ({len(enriched)} items)")


def stage_compose(date_str: str) -> None:
    date_dir = _date_dir(date_str)
    review_text = None
    if (date_dir / "04_review.md").exists():
        with open(date_dir / "04_review.md", "r", encoding="utf-8") as f:
            review_text = f.read()
    raw3 = _load_json(date_dir / "03_review_input.json")
    items = raw3.get("items", []) if raw3 else []
    issue_md = compose_issue(date_str, review_text, items, raw3.get("stats") if raw3 else {})
    (date_dir / "05_issue.md").write_text(issue_md, encoding="utf-8")
    _update_state(date_dir, stage="compose")
    print(f"[compose] wrote {date_dir / '05_issue.md'}")


def stage_deliver(date_str: str, dry_run: bool = False) -> None:
    date_dir = _date_dir(date_str)
    issue_path = date_dir / "05_issue.md"
    if not issue_path.exists():
        print("[deliver] 05_issue.md not found")
        return
    issue = issue_path.read_text(encoding="utf-8")
    ok = deliver_issue(config.RECIPIENT, f"Таймс — выпуск за {date_str}", issue, dry_run=dry_run)
    _update_state(date_dir, stage="deliver", sent=ok if not dry_run else None)
    print(f"[deliver] sent={ok} (dry_run={dry_run})")


def main() -> None:
    parser = argparse.ArgumentParser(description="Конвейер «Таймс»")
    parser.add_argument("stage", choices=["collect", "filter", "enrich", "compose", "deliver", "run", "test-key"])
    parser.add_argument("--date", default=_today())
    parser.add_argument("--start", default=None, help="ISO start (test window)")
    parser.add_argument("--end", default=None, help="ISO end (test window)")
    parser.add_argument("--sources", default=None, help="Комма-разделённый список источников")
    parser.add_argument("--dry-run", action="store_true", help="Не отправлять письмо (только вывести)")
    args = parser.parse_args()

    sources = args.sources.split(",") if args.sources else None

    # Тестовое окно (--start/--end) или окнa по источникам (SOURCE_WINDOW_DAYS).
    explicit_window = args.start is not None or args.end is not None
    start = _parse_date(args.start)
    end = _parse_date(args.end)
    if explicit_window:
        now = datetime.now(timezone.utc)
        if start is None:
            start = now - timedelta(days=1)
        if end is None:
            end = now
        # Окно включительно: «до 2026-11-10» = вся 10-я. end_inclusive используется для
        # проверки окна; оригинальный end передаётся в fetcher'ы (запрос ArXiv).
        end_inclusive = end
        if args.end is not None and len(args.end.strip()) == 10:
            end_inclusive = end + timedelta(days=1)
    else:
        end_inclusive = end

    if args.stage == "run":
        stage_collect(args.date, start, end, sources)
        stage_filter(args.date, start, end_inclusive, explicit_window)
        stage_enrich(args.date)
    elif args.stage == "collect":
        stage_collect(args.date, start, end, sources)
    elif args.stage == "filter":
        stage_filter(args.date, start, end_inclusive, explicit_window)
    elif args.stage == "enrich":
        stage_enrich(args.date)
    elif args.stage == "compose":
        stage_compose(args.date)
    elif args.stage == "deliver":
        stage_deliver(args.date, dry_run=args.dry_run)
    elif args.stage == "test-key":
        stage_test_key()


def stage_test_key() -> None:
    """Проверяет работоспособность Brevo API ключа.

    Вызывает GET /v3/account — эндпоинт, который требует API key, но ничего не отправляет.
    Возвращает True при успехе (ключ валиден), False при ошибке.
    """
    from times.deliver import _load_env, _env

    env_file = _load_env(config.ENV_PATH)
    api_key = _env("BREVO_API_KEY", env_file)
    if not api_key:
        print("[test-key] BREVO_API_KEY not found (set TIMES_BREVO_API_KEY or BREVO_API_KEY)")
        return
    try:
        response = httpx.get(
            "https://api.brevo.com/v3/account",
            headers={"api-key": api_key},
            timeout=30.0,
        )
        if response.status_code == 200:
            data = response.json()
            company = data.get("companyName", "")
            email = data.get("email", "")
            print(f"[test-key] OK — Brevo API key valid (company: {company}, email: {email})")
        elif response.status_code == 403:
            # Key is valid but lacks account-resource permission — likely a transactional-email key.
            # The plugin uses /v3/smtp/email, so this is inconclusive; note it.
            print(f"[test-key] KEY VALID — HTTP 403: key is authorized but not for resource 'account'.")
            print(f"[test-key] This is expected for a transactional-email key. To fully verify,")
            print(f"[test-key] send a test email via the deliver stage (dry_run=false) or check the Brevo dashboard.")
        else:
            print(f"[test-key] FAILED — HTTP {response.status_code}: {response.text[:300]}")
    except Exception as e:
        print(f"[test-key] FAILED — {e}")


if __name__ == "__main__":
    main()
