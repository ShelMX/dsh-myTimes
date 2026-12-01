# Таймс — ежедневная AI-газета в email

«Таймс» собирает AI-новости за сутки из пула источников, фильтрует их по темам,
агент пишет аннотации, а конвейер верстает и отправляет письмо.

## Архитектура (см. [docs/times/SDD.md](../docs/times/SDD.md))

```
collect → filter → enrich → [агент: review] → compose → deliver
   01          02          03          04              05          (email)
```

- **Машина**: collect, filter, enrich, compose, deliver (Python, `times/`).
- **Агент**: review — читает `03_review_input.json`, пишет `04_review.md`.

### Расписание (DSH)

- **06:00 МСК** (TASK_A, см. [docs/times/TASK_A.md](../docs/times/TASK_A.md)):
  `python3 -m times.pipeline run --date <СЕГОДНЯ>` + агентное ревью → `04_review.md`.
- **10:00 МСК** (TASK_B, см. [docs/times/TASK_B.md](../docs/times/TASK_B.md)):
  `python3 -m times.pipeline compose --date <СЕГОДНЯ>` +
  `python3 -m times.pipeline deliver --date <СЕГОДНЯ>` → письмо уходит.

## Источники (см. [docs/times/URD.md](../docs/times/URD.md))

Habr, TProger, ArXiv, GitHub Trending, Hugging Face, OpenAI, DeepMind, Anthropic,
Google AI, Mistral. Reddit, Meta, xAI, NVIDIA — исключены (недоступны с машины).

## Запуск

```
# Полный цикл (машина + агент делает ревью отдельно)
python3 -m times.pipeline run --date 2026-11-27

# Отдельные стадии
python3 -m times.pipeline collect --date 2026-11-27
python3 -m times.pipeline filter  --date 2026-11-27
python3 -m times.pipeline enrich  --date 2026-11-27
python3 -m times.pipeline compose --date 2026-11-27
python3 -m times.pipeline deliver --date 2026-11-27

# Тестовые периоды (ArXiv поддерживает диапазон дат)
python3 -m times.pipeline run --date 2026-11-05 --start 2026-11-01 --end 2026-11-10

# Без отправки (только вывод текста)
python3 -m times.pipeline deliver --date 2026-11-27 --dry-run
```

## Файлы handoff

`times/data/<YYYY-MM-DD>/`:

| Файл | Кто пишет |
|---|---|
| `01_collected.json` | collect |
| `02_filtered.json` | filter |
| `03_review_input.json` | enrich |
| `04_review.md` | **агент** |
| `05_issue.md` | compose |
| `state.json` | все стадии (статус, статистика, `review_ready`, `sent`) |

## Тестирование

```
python3 -m pytest times/tests/ -q
```

Сценарии acceptance — см. [docs/times/TESTING.md](../docs/times/TESTING.md).

## Конфиг

Все настройки — в `times/config.py` (получатель, лимиты, темы, источники, окна).
Креды Brevo — в `.env` в корне воркспейса.
