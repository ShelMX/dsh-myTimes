/**
 * «Таймс» — страница настроек (settings.section).
 *
 * Полная форма: основные поля, расписания, источники, провайдеры доставки
 * (smtp / brevo-api / webhook / none) + write-only secret-поля.
 *
 * Читает/пишет конфиг через ctx.configForms (built-in path, volatile fields).
 * Секреты (SMTP-пароль, Brevo API key, webhook auth) — write-only: значение
 * никогда не возвращается, форма показывает только «заполнено/пусто».
 */

window.__ModuleLoader__.load({
  id: '@shelestlv/times-digest',
  factory(require) {
    const React = require('react');
    const h = React.createElement;

    const NS = 'times-digest';

    const DICT = {
      en: {
        nav: 'Times',
        sectionGeneral: 'General',
        sectionSchedule: 'Schedules',
        sectionSources: 'Sources and topics',
        sectionSmtp: 'SMTP',
        sectionBrevo: 'Brevo API',
        sectionWebhook: 'Webhook',
        recipient: 'Recipient',
        recipientHint: 'Email address for the daily issue',
        dataDir: 'Data directory',
        dataDirHint: 'Absolute path for handoff files and dedup.db (default: <DSH_PROFILE_DIR>/times-data)',
        emailProvider: 'Email provider',
        timezone: 'Timezone',
        timezoneHint: 'IANA zone, e.g. Europe/Moscow',
        productionTime: 'Production time',
        deliveryTime: 'Delivery time',
        autoSchedule: 'Create schedules',
        autoScheduleHint: 'Plugin creates/updates the two daily schedules (06:00 production, 10:00 delivery)',
        rateLimitSeconds: 'Rate limit (seconds)',
        topics: 'Topics',
        topicsHint: 'Comma-separated keywords (e.g. llm, agents, harness)',
        sources: 'Sources',
        sourcesHint: 'Comma-separated source names (e.g. Habr, ArXiv, GitHub)',
        pythonPath: 'Python executable',
        smtpHost: 'SMTP host',
        smtpPort: 'SMTP port',
        smtpLogin: 'SMTP login',
        smtpSenderEmail: 'SMTP sender email',
        smtpPassword: 'SMTP password',
        smtpPasswordHint: 'Write-only: never displayed',
        brevoSenderEmail: 'Brevo sender email',
        brevoApiKey: 'Brevo API key',
        brevoApiKeyHint: 'Write-only: never displayed',
        webhookUrl: 'Webhook URL',
        webhookAuthHeader: 'Webhook auth header',
        webhookAuthHeaderHint: 'Write-only: value of the Authorization header, e.g. "Bearer …"',
        configured: 'configured',
        notConfigured: 'not configured',
        statusLoading: 'Loading…',
        statusUnavailable: 'Unavailable (plugin not active)',
        statusReadOnly: 'Read-only (not writable)',
      },
      ru: {
        nav: 'Таймс',
        sectionGeneral: 'Основное',
        sectionSchedule: 'Расписания',
        sectionSources: 'Источники и темы',
        sectionSmtp: 'SMTP',
        sectionBrevo: 'Brevo API',
        sectionWebhook: 'Webhook',
        recipient: 'Получатель',
        recipientHint: 'Email для ежедневного выпуска',
        dataDir: 'Каталог данных',
        dataDirHint: 'Абсолютный путь для handoff и dedup.db (по умолчанию: <DSH_PROFILE_DIR>/times-data)',
        emailProvider: 'Провайдер доставки',
        timezone: 'Таймзона',
        timezoneHint: 'IANA-зона, например Europe/Moscow',
        productionTime: 'Время сборки',
        deliveryTime: 'Время отправки',
        autoSchedule: 'Создавать расписания',
        autoScheduleHint: 'Плагин создаёт/обновляет два ежедневных расписания (06:00 сбор, 10:00 отправка)',
        rateLimitSeconds: 'Лимит отправок (сек)',
        topics: 'Темы',
        topicsHint: 'Ключевые слова через запятую (например, llm, agents, harness)',
        sources: 'Источники',
        sourcesHint: 'Имена источников через запятую (например, Habr, ArXiv, GitHub)',
        pythonPath: 'Python-интерпретатор',
        smtpHost: 'SMTP-хост',
        smtpPort: 'SMTP-порт',
        smtpLogin: 'SMTP-логин',
        smtpSenderEmail: 'SMTP-отправитель',
        smtpPassword: 'SMTP-пароль',
        smtpPasswordHint: 'Только запись: никогда не показывается',
        brevoSenderEmail: 'Brevo-отправитель',
        brevoApiKey: 'Brevo API key',
        brevoApiKeyHint: 'Только запись: никогда не показывается',
        webhookUrl: 'URL webhook',
        webhookAuthHeader: 'Webhook auth header',
        webhookAuthHeaderHint: 'Только запись: значение заголовка Authorization, например "Bearer …"',
        configured: 'заполнено',
        notConfigured: 'пусто',
        statusLoading: 'Загрузка…',
        statusUnavailable: 'Недоступно (плагин не активен)',
        statusReadOnly: 'Только чтение (недоступно для записи)',
      },
    };

    const PROVIDER_LABELS = {
      en: { smtp: 'SMTP', 'brevo-api': 'Brevo API', webhook: 'Webhook', none: 'None (dry run)' },
      ru: { smtp: 'SMTP', 'brevo-api': 'Brevo API', webhook: 'Webhook', none: 'Ничего (dry run)' },
    };
    const providerLabel = (lang, p) => {
      const key = (lang || '').startsWith('ru') ? 'ru' : 'en';
      return PROVIDER_LABELS[key][p] ?? p;
    };

    function Field({ label, hint, children }) {
      return h('div', { className: 'times-field' },
        h('div', { className: 'times-field-label' }, label),
        children,
        hint ? h('div', { className: 'times-field-hint' }, hint) : null,
      );
    }

    function TextInput({ value, onChange, placeholder, type = 'text', disabled }) {
      return h('input', {
        type,
        className: 'times-input',
        value: value ?? '',
        placeholder: placeholder ?? '',
        disabled: disabled ?? false,
        onChange: (e) => onChange(e.target.value),
        spellCheck: false,
      });
    }

    function SecretInput({ value, onChange, hint, placeholder, disabled }) {
      // value is never the secret — only presence is known. Show placeholder only.
      return h('input', {
        type: 'password',
        className: 'times-input',
        value: '',
        placeholder: placeholder ?? '',
        disabled: disabled ?? false,
        onChange: (e) => onChange(e.target.value),
        spellCheck: false,
      });
    }

    function Section({ title }) {
      return h('div', { className: 'times-section-title' }, title);
    }

    function TimesFormRow({ useForm, form, t, describe }) {
      const view = describe?.namespace('times-digest');
      const secrets = view?.secrets ?? [];
      const snapshot = useForm((v) => v);
      const value = snapshot?.value ?? {};
      const writable = snapshot?.writable !== false;
      const status = snapshot?.status;

      const setField = (field, v) => {
        if (!writable) return;
        form.set(field, v).catch(() => {});
      };

      const arrayValue = (field) => (Array.isArray(value[field]) ? value[field].join(', ') : (value[field] ?? ''));
      const setArray = (field, raw) => {
        const parts = raw.split(',').map((s) => s.trim()).filter(Boolean);
        setField(field, parts);
      };

      if (status === 'loading') {
        return h('div', { className: 'times-form' }, h('div', { className: 'times-status' }, t('statusLoading')));
      }
      if (status === 'unavailable') {
        return h('div', { className: 'times-form' }, h('div', { className: 'times-status' }, t('statusUnavailable')));
      }

      const secretsMap = {};
      if (Array.isArray(secrets)) {
        for (const s of secrets) {
          if (Array.isArray(s.path) && s.path.length === 1) secretsMap[s.path[0]] = s.set;
        }
      }

      return h('div', { className: 'times-form' },
        h(Section, { key: 'g', title: t('sectionGeneral') }),
        h(Field, { key: 'recipient', label: t('recipient'), hint: t('recipientHint') },
          h(TextInput, { value: value.recipient, onChange: (v) => setField('recipient', v), placeholder: 'you@example.com', disabled: !writable }),
        ),
        h(Field, { key: 'dataDir', label: t('dataDir'), hint: t('dataDirHint') },
          h(TextInput, { value: value.dataDir, onChange: (v) => setField('dataDir', v), placeholder: '<DSH_PROFILE_DIR>/times-data', disabled: !writable }),
        ),
        h(Field, { key: 'provider', label: t('emailProvider') },
          h('select', {
            className: 'times-input',
            value: value.emailProvider ?? 'smtp',
            disabled: !writable,
            onChange: (e) => setField('emailProvider', e.target.value),
          },
            Object.keys(PROVIDER_LABELS.en).map((p) =>
              h('option', { key: p, value: p }, providerLabel(document.documentElement.lang || 'en', p)),
            ),
          ),
        ),
        h(Field, { key: 'timezone', label: t('timezone'), hint: t('timezoneHint') },
          h(TextInput, { value: value.timezone, onChange: (v) => setField('timezone', v), placeholder: 'Europe/Moscow', disabled: !writable }),
        ),
        h(Field, { key: 'rateLimit', label: t('rateLimitSeconds') },
          h(TextInput, { type: 'number', value: value.rateLimitSeconds ?? '', onChange: (v) => setField('rateLimitSeconds', Number(v) || 0), placeholder: '3600', disabled: !writable }),
        ),

        h(Section, { key: 's', title: t('sectionSchedule') }),
        h(Field, { key: 'autoSchedule', label: t('autoSchedule'), hint: t('autoScheduleHint') },
          h('input', {
            type: 'checkbox',
            checked: value.autoSchedule === true,
            disabled: !writable,
            onChange: (e) => setField('autoSchedule', e.target.checked),
          }),
        ),
        h(Field, { key: 'prodTime', label: t('productionTime') },
          h(TextInput, { value: value.productionTime, onChange: (v) => setField('productionTime', v), placeholder: '06:00', disabled: !writable }),
        ),
        h(Field, { key: 'delTime', label: t('deliveryTime') },
          h(TextInput, { value: value.deliveryTime, onChange: (v) => setField('deliveryTime', v), placeholder: '10:00', disabled: !writable }),
        ),

        h(Section, { key: 'src', title: t('sectionSources') }),
        h(Field, { key: 'sources', label: t('sources'), hint: t('sourcesHint') },
          h(TextInput, { value: arrayValue('sources'), onChange: (v) => setArray('sources', v), placeholder: 'Habr, ArXiv, GitHub', disabled: !writable }),
        ),
        h(Field, { key: 'topics', label: t('topics'), hint: t('topicsHint') },
          h(TextInput, { value: arrayValue('topics'), onChange: (v) => setArray('topics', v), placeholder: 'llm, agents, harness', disabled: !writable }),
        ),
        h(Field, { key: 'pythonPath', label: t('pythonPath') },
          h(TextInput, { value: value.pythonPath, onChange: (v) => setField('pythonPath', v), placeholder: 'python3', disabled: !writable }),
        ),

        h(Section, { key: 'smtp', title: t('sectionSmtp') }),
        h(Field, { key: 'smtpHost', label: t('smtpHost') },
          h(TextInput, { value: value.smtpHost, onChange: (v) => setField('smtpHost', v), placeholder: 'smtp.brevo.com', disabled: !writable }),
        ),
        h(Field, { key: 'smtpPort', label: t('smtpPort') },
          h(TextInput, { value: value.smtpPort, onChange: (v) => setField('smtpPort', v), placeholder: '587', disabled: !writable }),
        ),
        h(Field, { key: 'smtpLogin', label: t('smtpLogin') },
          h(TextInput, { value: value.smtpLogin, onChange: (v) => setField('smtpLogin', v), disabled: !writable }),
        ),
        h(Field, { key: 'smtpSender', label: t('smtpSenderEmail') },
          h(TextInput, { value: value.smtpSenderEmail, onChange: (v) => setField('smtpSenderEmail', v), placeholder: 'you@example.com', disabled: !writable }),
        ),
        h(Field, { key: 'smtpPassword', label: t('smtpPassword'), hint: t('smtpPasswordHint') },
          h('div', { className: 'times-secret-wrap' },
            h(SecretInput, { onChange: (v) => setField('smtpPassword', v), disabled: !writable }),
            h('span', { className: 'times-secret-status' }, secretsMap.smtpPassword === true ? t('configured') : t('notConfigured')),
          ),
        ),

        h(Section, { key: 'brevo', title: t('sectionBrevo') }),
        h(Field, { key: 'brevoSender', label: t('brevoSenderEmail') },
          h(TextInput, { value: value.brevoSenderEmail, onChange: (v) => setField('brevoSenderEmail', v), placeholder: 'you@example.com', disabled: !writable }),
        ),
        h(Field, { key: 'brevoApiKey', label: t('brevoApiKey'), hint: t('brevoApiKeyHint') },
          h('div', { className: 'times-secret-wrap' },
            h(SecretInput, { onChange: (v) => setField('brevoApiKey', v), disabled: !writable }),
            h('span', { className: 'times-secret-status' }, secretsMap.brevoApiKey === true ? t('configured') : t('notConfigured')),
          ),
        ),

        h(Section, { key: 'webhook', title: t('sectionWebhook') }),
        h(Field, { key: 'webhookUrl', label: t('webhookUrl') },
          h(TextInput, { value: value.webhookUrl, onChange: (v) => setField('webhookUrl', v), placeholder: 'https://example.com/webhook', disabled: !writable }),
        ),
        h(Field, { key: 'webhookAuth', label: t('webhookAuthHeader'), hint: t('webhookAuthHeaderHint') },
          h('div', { className: 'times-secret-wrap' },
            h(SecretInput, { onChange: (v) => setField('webhookAuthHeader', v), disabled: !writable }),
            h('span', { className: 'times-secret-status' }, secretsMap.webhookAuthHeader === true ? t('configured') : t('notConfigured')),
          ),
        ),
      );
    }

    function TimesSection({ renderSlot }) {
      return h('div', { className: 'times-section' }, renderSlot('times-digest.item', {}));
    }

    return {
      inject: ['slots', 'locale', 'configForms'],
      apply(ctx) {
        ctx.effect(() => ctx.locale.register(NS, DICT), 'times-digest: dictionaries');
        const t = ctx.locale.bind(NS);

        ctx.slots.inject('settings.section', () => ctx.slots.register({
          name: 'settings.section',
          id: 'times-digest',
          order: 0,
          label: () => t('nav'),
          locale: NS,
          children: { 'times-digest.item': { kind: 'list', scope: 'root' } },
        }, TimesSection));

        ctx.slots.inject('times-digest.item', () => ctx.slots.register({
          name: 'times-digest.item',
          id: 'form',
          order: 0,
          locale: NS,
          inject: () => {
            const form = ctx.configForms.get('times-digest');
            return {
              hooks: { form: form.store },
              form,
              t,
              describe: ctx.configForms.describe(),
            };
          },
        }, TimesFormRow));

        // Inline styles — unmount-safe (rendered as elements)
        ctx.effect(() => {
          if (typeof document === 'undefined') return;
          if (document.querySelector('style[data-plugin-css="@shelestlv/times-digest/times-digest.css"]')) return;
          const tag = document.createElement('style');
          tag.dataset.plugin = '@shelestlv/times-digest';
          tag.dataset.pluginCss = '@shelestlv/times-digest/times-digest.css';
          tag.textContent = `
.times-section { padding: 16px 24px; }
.times-form { display: flex; flex-direction: column; gap: 14px; max-width: 720px; }
.times-section-title { font-size: 12px; text-transform: uppercase; letter-spacing: .08em; color: var(--dsw-alias-label-secondary, #888); border-bottom: 1px solid var(--dsw-alias-border-l2, #e5e5e5); padding-bottom: 6px; margin-top: 8px; }
.times-field { display: flex; flex-direction: column; gap: 4px; }
.times-field-label { font-size: 13px; font-weight: 600; }
.times-field-hint { font-size: 11px; color: var(--dsw-alias-label-secondary, #888); }
.times-input { padding: 7px 10px; font-size: 13px; border: 1px solid var(--dsw-alias-border-l2, #d0d0d0); border-radius: 6px; background: var(--dsw-alias-surface, #fff); color: inherit; font-family: inherit; }
.times-input:focus { outline: 2px solid var(--dsw-alias-accent, #247bbf); outline-offset: -1px; }
.times-secret-wrap { display: flex; gap: 10px; align-items: center; }
.times-secret-wrap .times-input { flex: 1; }
.times-secret-status { font-size: 12px; color: var(--dsw-alias-label-secondary, #888); min-width: 90px; }
.times-status { color: var(--dsw-alias-label-secondary, #888); padding: 12px 0; font-size: 13px; }
`;
          document.head.appendChild(tag);
          return () => tag.remove();
        }, 'times-digest: styles');
      },
    };
  },
});
