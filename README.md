# times-digest

Отчуждаемый плагин «Таймс» для DeepSeek Harness — ежедневная AI-газета по email.

Ежедневно в заданное время (по умолчанию 06:00 сборка и 10:00 отправка) плагин:

1. **Собирает** новости из источников (Habr, tProger, ArXiv, GitHub, Hugging Face,
   OpenAI, DeepMind, Anthropic, Google AI, Mistral);
2. **Фильтрует** — дедуп по URL, релевантность по темам, лимит на источник;
3. **Ревью** — агент (через скилл `times-review`) пишет ленту с аннотациями,
   свежестью, противоречиями, «что дальше» и «о чём молчит»;
4. **Верстает** письмо и **отправляет** через выбранного провайдера.

## Архитектура

```
collect → filter → enrich → [агент: review] → compose → deliver
```

- **Python** (`times/` внутри плагина) — конвейер: сбор, дедуп, фильтр, обогащение
  текстами, верстка, отправка. Вызывается плагином через subprocess.
- **Хост** (`index.js`) — Config-схема, расписания, скилл, тулы, settings-policy.
- **Клиент** (`client.js`) — страница настроек в слоте `settings.section`.

## Установка

1. Клонировать репозиторий: `git clone <url> ~/times-digest`
2. Установить как bundle через Plugin Manager (`install_bundle` — каталог репозитория).
   Требуется `pnpm` на PATH у harness (`corepack enable` или `~/.local/bin/pnpm` в PATH).
   Без pnpm `install_bundle` падает с `spawn pnpm ENOENT` — установка через GUI работает
   только если pnpm доступен в среде GUI.
3. Открыть Настройки → Таймс, заполнить поля:
   - **Получатель** — email для выпуска;
   - **Каталог данных** — абсолютный путь (по умолчанию `<DSH_PROFILE_DIR>/times-data`);
   - **Провайдер доставки** — smtp / brevo-api / webhook / none;
   - **Таймзона**, **времена** расписаний, **лимит отправок**;
   - **Источники и темы** — через запятую;
   - **SMTP / Brevo API / Webhook** — провайдер-специфичные поля.
4. Заполнить secret-поля (SMTP-пароль, Brevo API key, webhook auth header).
   Значения не показываются после сохранения — только индикатор «заполнено/пусто».
5. Проверить: инструмент `times.pipeline` с `stage: "run"`, затем `times.status`.

## Установка для агента (не для человека)

Если вы — агент, установивший этот плагин:

1. **Склонируйте репозиторий** в `~/times-digest` (или другой путь):
   `git clone <url> ~/times-digest`
2. **Установите как bundle** через Plugin Manager (`install_bundle` — каталог репозитория).
   Требуется `pnpm` на PATH у harness (`corepack enable` или `~/.local/bin/pnpm` в PATH).
   Без pnpm `install_bundle` падает с `spawn pnpm ENOENT`.
3. **Откройте Настройки → Таймс** и заполните поля (см. ниже).
4. **Проверьте** — инструмент `times.pipeline` с `stage: "run"`, затем `times.status`.
5. **Не редактируйте** `cordis.patch.yml` вручную — он управляется плагином.
6. **Не храните секреты в коде** — секреты (SMTP-пароль, Brevo API key, webhook auth)
   задаются только через поля конфигурации (role('secret')), они redacted из wire-канала.

## Дисклеймер о настройке

- **Секреты** — `role('secret')` поля конфига, redacted из wire, но хранятся в
  profile patch (`cordis.patch.yml`). Полная миграция на `ctx.credentials.modifyRecord()` — v2.
- **Страница настроек** — поля + write-only secret-поля. Статус выпуска и кнопки
  «собрать/отправить» — v2. Статус и запуск доступны агенту через тулы `times.status` / `times.pipeline`.
- **Python-зависимости** — python3 + httpx + tenacity + beautifulsoup4. Плагин не
  устанавливает пакеты сам — они должны быть в окружении Python.
- **Расписания** — создаются плагином; старые расписания (TASK_A/TASK_B) не удаляются
  автоматически — их нужно удалить вручную или через `schedule_edit`.
- **Нет npm-публикации в v1** — репозиторий + `install_bundle`.

## Провайдеры доставки

| Провайдер | Что нужно |
|---|---|
| `smtp` | SMTP-хост/порт/логин/пароль + отправитель (Brevo, Gmail, Mailgun, …) |
| `brevo-api` | Brevo API key + отправитель |
| `webhook` | URL webhook + (опционально) заголовок Authorization |
| `none` | Ничего — письмо печатается в stdout, не отправляется (для тестов) |

Креды хранятся как `role('secret')` поля конфигурации — они redacted из wire-канала,
но лежат в profile patch (`cordis.patch.yml`). Если это неприемлемо — храните креды
через `ctx.credentials.modifyRecord()` (см. ниже).

## Расписания

При включении плагин создаёт/обновляет два расписания:

- **06:00** — сборка: `times.pipeline` (run) + ревью через скилл `times-review`;
- **10:00** — отправка: `compose` + `deliver`.

При выключении плагина — удаляет расписания, которые создал он сам.
При изменении `autoSchedule`, времён, таймзоны — расписания синхронизируются.

Расписания используют target `new_once` (первое доставление создаёт одну сессию,
последующие — идут в неё же) с `cwd = dataDir` и preset `cordis`. Все отправки живут в
одном треде — он наращивается информацией по выпускам.

## Тулы для агента

- `times.pipeline({ stage, date?, dryRun? })` — запустить стадию конвейера.
  С stage `run` — collect+filter+enrich; `compose` — верстка; `deliver` — отправка.
  Stage `test-key` — проверка Brevo API ключа (GET /v3/account, ничего не отправляет).
- `times.status({ date? })` — прочитать `state.json` за дату.

## Скилл

`times-review` — правила ревью ленты (формат, поля, анти-AI правила, голосование
по источникам). Загружается агентом при ревью.

## Структура репозитория

```
~/times-digest/
├── package.json          — манифест плагина
├── cordis.patch.yml      — insert-запись
├── index.js              — хост-половина
├── client.js             — страница настроек
├── locale/en.json, ru.json — метаданные плагина
├── icon.svg              — иконка
├── times/                — Python-конвейер
│   ├── config.py         — env-driven конфигурация
│   ├── pipeline.py       — CLI (collect/filter/enrich/compose/deliver/run)
│   ├── deliver.py        — провайдеры доставки
│   ├── fetchers/         — источники
│   └── tests/            — pytest (27 тестов)
└── README.md
```

## Ограничения (честно)

- **Секреты** — `role('secret')` поля конфига, redacted из wire, но хранятся в
  profile patch. Полная миграция на `ctx.credentials.modifyRecord()` — v2.
- **Страница настроек** — поля + write-only secret-поля. Статус выпуска и кнопки
  «собрать/отправить» — v2 (требуют custom remote method). Статус и запуск доступны
  агенту через тулы `times.status` / `times.pipeline`.
- **Python-зависимости** — python3 + httpx + tenacity + beautifulsoup4. Проверяются
  при включении (subprocess не запустится без них); плагин не устанавливает пакеты сам.
- **Расписания** — создаются плагином; старые расписания (TASK_A/TASK_B) не удаляются
  автоматически — их нужно удалить вручную или через `schedule_edit`.
- **Нет npm-публикации в v1** — репозиторий + `install_bundle`.

## Разработка

```bash
cd ~/times-digest
python3 -m pytest times/tests/ -q   # тесты
node -e "import('./index.js').then(m => console.log('Config fields:', Object.keys(m.Config.dict ?? {})))"
```
