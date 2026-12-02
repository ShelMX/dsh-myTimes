/**
 * «Таймс» — плагин для DeepSeek Harness.
 *
 * Ежедневная AI-газета по email: сбор новостей → ревью агентом → верстка → отправка.
 *
 * Хост-половина плагина:
 *   - Config-схема (volatile поля + secret поля);
 *   - расписания 06:00 (сбор) и 10:00 (отправка) — создаёт/обновляет/удаляет их сам;
 *   - скилл `times-review` — правила ревью ленты;
 *   - тулы `times.pipeline` и `times.status` для агента.
 *
 * Секреты (SMTP-пароль, Brevo API key, webhook auth) хранятся как role('secret')
 * поля конфигурации — они redacted из wire-канала, но лежат в profile patch.
 * Альтернатива — ctx.credentials.modifyRecord(); см. docs/DETAIL.md.
 */

import { readFile, writeFile, mkdir } from "node:fs/promises";
import { existsSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

import z from "@deepseek-ai/schemastery";
import { defineTool } from "@deepseek-ai/dsh-tools";

const PACKAGE_DIR = path.dirname(fileURLToPath(import.meta.url));
const TIMES_PACKAGE_DIR = path.join(PACKAGE_DIR, "times");

const SKILL_NAME = "times-review";
const SCHEDULE_PREFIX = "times-digest";
const DEFAULT_DATA_DIR = () => {
  const profileDir = process.env.DSH_PROFILE_DIR;
  if (!profileDir) return path.join(process.cwd(), "times-data");
  return path.join(profileDir, "times-data");
};

// --- Config-схема ---

export const Config = z.object({
  // --- Non-secret (volatile — редактируются без перезапуска) ---
  recipient: z.string().default("").volatile(),
  dataDir: z.string().default("").volatile(),
  emailProvider: z
    .union([
      z.const("smtp"),
      z.const("brevo-api"),
      z.const("webhook"),
      z.const("none"),
    ])
    .default("none")
    .volatile(),
  timezone: z.string().default("Europe/Moscow").volatile(),
  deliveryTime: z.string().default("10:00").volatile(),
  autoSchedule: z.boolean().default(true).volatile(),
  rateLimitSeconds: z.number().default(3600).volatile(),
  topics: z.array(z.string()).default([]).volatile(),
  sources: z.array(z.string()).default([]).volatile(),
  threadName: z.string().default("").volatile(),
  models: z.array(z.string()).default([]).volatile(),
  pythonPath: z.string().default("python3").volatile(),
  smtpHost: z.string().default("").volatile(),
  smtpPort: z.string().default("587").volatile(),
  smtpLogin: z.string().default("").volatile(),
  smtpSenderEmail: z.string().default("").volatile(),
  brevoSenderEmail: z.string().default("").volatile(),
  webhookUrl: z.string().default("").volatile(),
  // --- Secrets (role('secret') — redacted из wire; хранятся в profile patch) ---
  smtpPassword: z.string().role("secret").default("").volatile(),
  brevoApiKey: z.string().role("secret").default("").volatile(),
  webhookAuthHeader: z.string().role("secret").default("").volatile(),
});

// --- Prompts для расписаний ---

function productionPrompt(dataDir) {
  return [
    "Запусти сбор новостей для сегодняшнего выпуска «Таймс».",
    "",
    "1. Прочитай содержимое рабочего каталога (dataDir) — проверь, что уже есть в воркспейсе.",
    "   Если есть прошлые выпуски или файлы исследований — учитывай их при ревью.",
    "2. Вызови инструмент times.pipeline со stage 'run' (collect + filter + enrich).",
    "   Если какой-то источник упал — это нормально, он записан в state.json; не останавливайся.",
    "3. Прочитай файл data/<СЕГОДНЯ>/03_review_input.json (путь — внутри dataDir, переданном в инструмент).",
    "4. Проведи ревью ленты: прочитай скилл times-review и запиши ленту в data/<СЕГОДНЯ>/04_review.md.",
    "   При ревью учитывай содержимое воркспейса (прошлые выпуски, файлы исследований).",
    "5. Обогащай воркспейс файлами с содержимым статей и исследований:",
    "   - Сохрани 03_review_input.json и 04_review.md в data/<СЕГОДНЯ>/ — они уже там.",
    "   - Если есть значимые материалы — запиши краткий вывод в data/<СЕГОДНЯ>/notes.md.",
    "6. Обнови state.json: \"review_ready\": true.",
    "",
    "Не отправляй письмо — отправку делает сессия 10:00.",
    "",
    `Рабочая директория: ${dataDir}`,
  ].join("\n");
}

function deliveryPrompt() {
  return [
    "Собери и отправь выпуск «Таймс» за сегодня.",
    "",
    "1. Прочитай 04_review.md (data/<СЕГОДНЯ>/). Если его нет — сверься со state.json и сообщи, что ревью не готово.",
    "2. Вызови инструмент times.pipeline со stage 'compose' — он создаст 05_issue.md.",
    "3. Вызови инструмент times.pipeline со stage 'deliver' — он отправит письмо (или ничего не отправит, если провайдер 'none').",
    "",
    "Если письмо не отправилось (ошибка провайдера, лимит, нет ревью) — сообщи об этом в ответе, не выдумывай успех.",
  ].join("\n");
}

// --- Skill content (правила ревью, из STYLE.md) ---

const SKILL_CONTENT = `# times-review — ревью ленты «Таймс»

Прочитай 03_review_input.json — список материалов (title, url, source, published_at, content_md).
Запиши 04_review.md — ленту номера.

## Формат (строго)

\`\`\`
1. <Заголовок материала>
   <Источник> · <дата> · <ссылка>
   <Аннотация: 1–2 предложения на русском>
   Свежесть: свежий | вторичный
   Противоречия: <что> | не найдено
   Что дальше: <что> | не сказано
   О чём молчит: <что> | не указано
\`\`\`

## Правила

- 8–15 пунктов. Не растягивай; если материала мало — меньше.
- Аннотация — 1–2 предложения, что это и почему важно. Только по тексту.
- Свежесть — «свежий» (первичный материал/новость) или «вторичный» (пересказ/разбор/обзор уже вышедшего).
- Противоречия — внутренние противоречия или с другими материалами дня. Нет — «не найдено».
- Что дальше — что будет по материалу (дедлайн, релиз, следствие). Нет — «не сказано».
- О чём молчит — что важно, но автор не сказал. Нет — «не указано».
- Русский язык. Заголовки можно оставить оригинальными; аннотация — на русском.
- Ссылки — чистые, без utm (в JSON уже очищены, бери как есть).
- Без воды, активный залог, конкретика. Запрещены клише: «В быстро меняющемся мире…», «Важно отметить», «Погружиться в…», «Раскрыть потенциал…», «Навигировать в сложностях…».
- Галлюцинаций нет. Не было в материале — не писать. Не знаешь — «не сказано».
- Не бери все материалы одного источника; смешивай.
- Если материалов мало (0–3) — напиши, что за сутки мало нового, и перечисли то, что есть.
`;

// --- Helpers ---

function resolveDataDir(config) {
  const configured = config.dataDir.get();
  if (configured) return path.resolve(configured);
  return DEFAULT_DATA_DIR();
}

function envFor(config, dataDir) {
  const tz = config.timezone.get();
  const topics = config.topics.get();
  const sources = config.sources.get();
  const env = {
    PYTHONPATH: PACKAGE_DIR,
    TIMES_DATA_DIR: dataDir,
    TIMES_RECIPIENT: config.recipient.get() || "",
    TIMES_EMAIL_PROVIDER: config.emailProvider.get() || "smtp",
    TIMES_RATE_LIMIT_SECONDS: String(config.rateLimitSeconds.get() || 3600),
  };
  if (tz) env.TIMES_TIMEZONE = tz;
  if (Array.isArray(topics) && topics.length) env.TIMES_TOPIC_KEYWORDS = topics.join(",");
  if (Array.isArray(sources) && sources.length) env.TIMES_SOURCES = sources.join(",");
  const threadName = config.threadName.get();
  if (threadName) env.TIMES_THREAD_NAME = threadName;
  const models = config.models.get();
  if (Array.isArray(models) && models.length) env.TIMES_MODELS = models.join(",");
  // Non-secret provider config
  const smtpHost = config.smtpHost.get();
  const smtpPort = config.smtpPort.get();
  const smtpLogin = config.smtpLogin.get();
  const smtpSender = config.smtpSenderEmail.get();
  if (smtpHost) env.SMTP_HOST = smtpHost;
  if (smtpPort) env.SMTP_PORT = String(smtpPort);
  if (smtpLogin) env.SMTP_LOGIN = smtpLogin;
  if (smtpSender) env.SMTP_SENDER_EMAIL = smtpSender;
  const brevoSender = config.brevoSenderEmail.get();
  if (brevoSender) env.BREVO_SENDER_EMAIL = brevoSender;
  const webhookUrl = config.webhookUrl.get();
  if (webhookUrl) env.TIMES_WEBHOOK_URL = webhookUrl;
  // Secrets
  const smtpPassword = config.smtpPassword.get();
  if (smtpPassword) env.SMTP_PASSWORD = smtpPassword;
  const brevoApiKey = config.brevoApiKey.get();
  if (brevoApiKey) env.BREVO_API_KEY = brevoApiKey;
  const webhookAuth = config.webhookAuthHeader.get();
  if (webhookAuth) env.TIMES_WEBHOOK_AUTH_HEADER = webhookAuth;
  return env;
}

async function runPipeline(ctx, config, stage, date, dryRun = false) {
  const dataDir = resolveDataDir(config);
  await mkdir(dataDir, { recursive: true });
  const env = envFor(config, dataDir);
  const pythonPath = config.pythonPath.get() || "python3";
  const executable = await ctx.subprocess.resolveExecutable(pythonPath).catch(() => pythonPath);
  const argv = [executable, "-m", "times.pipeline", stage];
  if (date) argv.push("--date", date);
  if (dryRun) argv.push("--dry-run");
  const handle = ctx.subprocess.spawn({
    argv,
    cwd: dataDir,
    stdio: {
      stdin: "ignore",
      stdout: { maxBytes: 256 * 1024 },
      stderr: { maxBytes: 64 * 1024 },
    },
    graceMs: 120_000,
    env,
  });
  const { exitCode, signal } = await handle.done;
  const stdout = handle.collected?.stdout?.readFrom(0);
  const stderr = handle.collected?.stderr?.readFrom(0);
  return {
    exitCode,
    signal,
    stdout: stdout?.text ?? "",
    stderr: stderr?.text ?? "",
    dataDir,
    date,
  };
}

async function readState(config, date) {
  const dataDir = resolveDataDir(config);
  const statePath = path.join(dataDir, date, "state.json");
  if (!existsSync(statePath)) return null;
  try {
    const raw = await readFile(statePath, "utf8");
    return JSON.parse(raw);
  } catch {
    return null;
  }
}


async function checkPythonDeps(ctx, config) {
  const dataDir = resolveDataDir(config);
  const env = envFor(config, dataDir);
  const pythonPath = config.pythonPath.get() || "python3";
  try {
    const executable = await ctx.subprocess.resolveExecutable(pythonPath).catch(() => pythonPath);
    const handle = ctx.subprocess.spawn({
      argv: [executable, "-c", "import httpx, tenacity, bs4"],
      cwd: dataDir,
      stdio: { stdin: "ignore", stdout: { maxBytes: 4 * 1024 }, stderr: { maxBytes: 8 * 1024 } },
      graceMs: 15_000,
      env,
    });
    const { exitCode } = await handle.done;
    if (exitCode !== 0) {
      const stderr = handle.collected?.stderr?.readFrom(0)?.text ?? "";
      ctx.logger?.warn?.("times-digest: python deps missing (httpx/tenacity/bs4) — pipeline stages will fail: %s", stderr.trim().slice(0, 300));
    }
  } catch (error) {
    ctx.logger?.warn?.("times-digest: python dependency check failed: %s", error?.message ?? error);
  }
}

// --- Schedule sync ---

async function syncSchedules(ctx, config, opts = {}) {
  const auto = config.autoSchedule.get();
  const dataDir = resolveDataDir(config);
  const tz = config.timezone.get() || "Europe/Moscow";
  const threadName = (config.threadName.get() || "").trim() || SCHEDULE_PREFIX;
  const scheduleProduction = `${threadName}: production`;
  const scheduleDelivery = `${threadName}: delivery`;
  const delTime = config.deliveryTime.get() || "10:00";
  // Production starts 4 hours before delivery — the user sets only the
  // delivery time and production adapts to it.
  const [h, m] = delTime.split(":").map(Number);
  const prodTotal = (h * 60 + m - 240 + 24 * 60) % (24 * 60);
  const prodTime = `${String(Math.floor(prodTotal / 60)).padStart(2, "0")}:${String(prodTotal % 60).padStart(2, "0")}`;
  const normalize = (t) => (t.length === 5 ? `${t}:00` : t);

  // Find plugin-created schedules (by title)
  let existing = [];
  try {
    const list = await ctx.schedule.list({ limit: 500 });
    existing = (list.items ?? []).filter(
      (t) => t.title === scheduleProduction || t.title === scheduleDelivery,
    );
  } catch (error) {
    ctx.logger?.warn?.("times-digest: failed to list schedules: %s", error?.message ?? error);
    return;
  }

  if (!auto) {
    // autoSchedule off — delete plugin-created schedules
    for (const task of existing) {
      try {
        await ctx.schedule.edit({ id: task.id, action: "delete" });
      } catch (error) {
        ctx.logger?.warn?.("times-digest: failed to delete schedule %s: %s", task.id, error?.message ?? error);
      }
    }
    return;
  }

  for (const [title, time, prompt] of [
    [scheduleProduction, normalize(prodTime), productionPrompt(dataDir)],
    [scheduleDelivery, normalize(delTime), deliveryPrompt()],
  ]) {
    const existingTask = existing.find((t) => t.title === title);
    const timing = { kind: "daily", daily: { time, time_zone: tz } };
    const target = { kind: "new_once", create: { cwd: dataDir, agentPreset: "cordis" } };
    try {
      if (existingTask) {
        await ctx.schedule.edit({
          id: existingTask.id,
          action: "update",
          patch: { title, prompt, timing, target },
        });
      } else {
        await ctx.schedule.create({ title, prompt, timing, target });
      }
    } catch (error) {
      ctx.logger?.warn?.("times-digest: failed to sync schedule %s: %s", title, error?.message ?? error);
    }
  }
}

// --- apply ---

export const inject = ["settings", "skills", "tools", "subprocess", "schedule"];

export function apply(ctx, config) {
  // Opt out of the auto-generated settings page (we ship our own).
  ctx.inject(["settings"], (child) => {
    child.effect(() => child.settings.configure({ auto: false }, ctx.fiber));
  });

  // Schedules: create/edit/delete on enable and config change.
  const sync = () => syncSchedules(ctx, config);
  ctx.effect(() => {
    sync();
    const off = ctx.on("settings/document-updated", (namespace) => {
      if (namespace === "times-digest") sync();
    });
    return async () => {
      off?.();
      // On unload: delete plugin-created schedules.
      await syncSchedules(ctx, { ...config, autoSchedule: { get: () => false } }).catch(() => {});
    };
  }, "times-digest: schedules");

  // Python dependency check (warn, never block)
  ctx.effect(() => {
    checkPythonDeps(ctx, config);
  }, "times-digest: python-check");

  // Skill times-review
  ctx.effect(() => {
    ctx.skills.register({
      name: SKILL_NAME,
      description:
        "Ревью ленты «Таймс»: прочитай 03_review_input.json и запиши 04_review.md с аннотациями, свежестью, противоречиями, что дальше и о чём молчит для каждого материала.",
      content: SKILL_CONTENT,
    });
  }, "times-digest: skill");

  // Tools
  ctx.effect(() => {
    ctx.tools.register(
      defineTool({
        name: "times.pipeline",
        description:
          "Запустить стадию конвейера «Таймс» (collect | filter | enrich | compose | deliver | run | test-key) для указанной даты. test-key — проверяет работоспособность Brevo API ключа (GET /v3/account, ничего не отправляет). Возвращает stdout/stderr и exitCode.",
        parameters: {
          stage: {
            type: "string",
            enum: ["collect", "filter", "enrich", "compose", "deliver", "run", "test-key"],
            description: "Стадия конвейера",
            required: true,
          },
          date: {
            type: "string",
            description: "Дата в формате YYYY-MM-DD (по умолчанию — сегодня)",
          },
          dryRun: {
            type: "boolean",
            description: "Не отправлять письмо (только вывод)",
          },
        },
        output: {
          schema: {
            type: "object",
            additionalProperties: true,
            properties: {
              exitCode: { type: "number" },
              stdout: { type: "string" },
              stderr: { type: "string" },
              dataDir: { type: "string" },
              date: { type: "string" },
            },
          },
          render: (args, value) => [
            { type: "text", text: `[times.pipeline ${args.stage} ${args.date ?? ""}] exit=${value?.exitCode}\n${value?.stdout ?? ""}${value?.stderr ? "\nstderr: " + value.stderr : ""}` },
          ],
        },
        isConcurrencySafe: () => false,
        async execute(args) {
          const result = await runPipeline(ctx, config, args.stage, args.date || null, args.dryRun === true);
          return { ...result, date: args.date || "" };
        },
      }),
    );

    ctx.tools.register(
      defineTool({
        name: "times.status",
        description:
          "Прочитать state.json за указанную дату (collected/filtered/final/review_ready/sent).",
        parameters: {
          date: {
            type: "string",
            description: "Дата в формате YYYY-MM-DD (по умолчанию — сегодня)",
          },
        },
        output: {
          schema: {
            type: "object",
            additionalProperties: true,
            properties: {
              state: { type: "object", additionalProperties: true },
              exists: { type: "boolean" },
            },
          },
          render: (args, value) => [
            {
              type: "text",
              text: value?.exists
                ? `[times.status ${args.date ?? "today"}]\n${JSON.stringify(value.state, null, 2)}`
                : `[times.status ${args.date ?? "today"}] state.json не найден`,
            },
          ],
        },
        isConcurrencySafe: () => true,
        async execute(args) {
          const date = args.date || new Date().toISOString().slice(0, 10);
          const state = await readState(config, date);
          return { exists: state !== null, state: state ?? {} };
        },
      }),
    );
  }, "times-digest: tools");
}
