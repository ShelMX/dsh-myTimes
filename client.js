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
        emailProvider: 'Email provider',
        timezone: 'Timezone',
        timezoneHint: 'IANA zone, e.g. Europe/Moscow',
        deliveryTime: 'Delivery time',
        autoSchedule: 'Create schedules',
        autoScheduleHint: 'Plugin creates/updates the two daily schedules (06:00 production, 10:00 delivery)',
        rateLimitSeconds: 'Rate limit (seconds)',
        topics: 'Topics',
        topicsHint: 'Comma-separated keywords (e.g. llm, agents, harness)',
        sources: 'Sources',
        sourcesHint: 'Comma-separated source names (e.g. Habr, ArXiv, GitHub)',
        threadName: 'Thread name',
        threadNameHint: 'Name of the thread used for the subscription',
        models: 'Models',
        modelsHint: 'Models used for the subscription (checked)',
        modelsNone: '— none —',
        modelsLoading: 'Loading models…',
        modelsError: 'Could not load models',
        modelsEmpty: 'No models available',
        sectionSubscription: 'Subscription',
        deliveryTimeHint: 'Delivery time (HH:mm). Production starts 4 hours earlier.',
        smtpHost: 'SMTP host',
        smtpPort: 'SMTP port',
        smtpLogin: 'SMTP login',
        smtpSenderEmail: 'SMTP sender email',
        smtpPassword: 'SMTP password',
        smtpPasswordHint: 'Write-only: never displayed',
        brevoSenderEmail: 'Brevo sender email',
        brevoApiKey: 'Brevo API key',
        brevoApiKeyHint: 'Write-only: never displayed. To test: ask the agent to run times.pipeline with stage "test-key".',
        testKeyButton: 'Test key',
        testKeyButtonHint: 'Ask the agent to run times.pipeline with stage "test-key" to check the key.',
        brevoSmtpTitle: 'SMTP (optional — for SMTP provider)',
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
        emailProvider: 'Провайдер доставки',
        timezone: 'Таймзона',
        timezoneHint: 'IANA-зона, например Europe/Moscow',
        deliveryTime: 'Время отправки',
        autoSchedule: 'Создавать расписания',
        autoScheduleHint: 'Плагин создаёт/обновляет два ежедневных расписания (06:00 сбор, 10:00 отправка)',
        rateLimitSeconds: 'Лимит отправок (сек)',
        topics: 'Темы',
        topicsHint: 'Ключевые слова через запятую (например, llm, agents, harness)',
        sources: 'Источники',
        sourcesHint: 'Имена источников через запятую (например, Habr, ArXiv, GitHub)',
        threadName: 'Название треда',
        threadNameHint: 'Название треда для подписки',
        models: 'Модели',
        modelsHint: 'Модели для подписки (отмеченные)',
        modelsNone: '— нет —',
        modelsLoading: 'Загрузка моделей…',
        modelsError: 'Не удалось загрузить модели',
        modelsEmpty: 'Нет доступных моделей',
        sectionSubscription: 'Подписка',
        deliveryTimeHint: 'Время отправки (ЧЧ:мм). Подготовка начинается за 4 часа.',
        smtpHost: 'SMTP-хост',
        smtpPort: 'SMTP-порт',
        smtpLogin: 'SMTP-логин',
        smtpSenderEmail: 'SMTP-отправитель',
        smtpPassword: 'SMTP-пароль',
        smtpPasswordHint: 'Только запись: никогда не показывается',
        brevoSenderEmail: 'Brevo-отправитель',
        brevoApiKey: 'Brevo API key',
        brevoApiKeyHint: 'Только запись: никогда не показывается. Для проверки: попроси агента запустить times.pipeline с stage "test-key".',
        testKeyButton: 'Проверить ключ',
        testKeyButtonHint: 'Попроси агента запустить times.pipeline с stage "test-key" для проверки ключа.',
        brevoSmtpTitle: 'SMTP (необязательно — для SMTP-провайдера)',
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

    function SecretInput({ value, onChange, hint, placeholder, disabled, configured }) {
      // The secret value never reaches the client — only presence. When
      // configured, show **** as a placeholder so the field doesn't look
      // empty, but the user can still type a new key (click to focus clears
      // the placeholder). The field is never readOnly — the user can update
      // the key at any time.
      const [focused, setFocused] = React.useState(false);
      const isEmpty = !value || value === '';
      return h('input', {
        type: 'password',
        className: 'times-input',
        value: value ?? '',
        placeholder: configured && isEmpty && !focused ? '••••••••' : (placeholder ?? ''),
        disabled: disabled ?? false,
        onFocus: () => setFocused(true),
        onBlur: () => setFocused(false),
        onChange: (e) => onChange(e.target.value),
        spellCheck: false,
      });
    }

    function Section({ title }) {
      return h('div', { className: 'times-section-title' }, title);
    }

    function ModelsPicker({ selected, onChange, disabled, t, remote }) {
      const [groups, setGroups] = React.useState([]);
      const [loading, setLoading] = React.useState(true);
      const [error, setError] = React.useState(null);

      React.useEffect(() => {
        let cancelled = false;
        (async () => {
          try {
            const response = await remote.session.modelCatalog();
            if (cancelled) return;
            if (!response || !response.ok) {
              setError((response && response.error && response.error.message) || 'modelCatalog failed');
              setLoading(false);
              return;
            }
            const catalog = response.value;
            const groupList = Array.isArray(catalog && catalog.groups) ? catalog.groups : [];
            if (!cancelled) setGroups(groupList);
          } catch (e) {
            if (!cancelled) setError(e instanceof Error ? e.message : String(e));
          } finally {
            if (!cancelled) setLoading(false);
          }
        })();
        return () => { cancelled = true; };
      }, [remote]);

      if (loading) return h('div', { className: 'times-status' }, t('modelsLoading') || 'Loading models…');
      if (error) return h('div', { className: 'times-status' }, t('modelsError') || 'Could not load models') + ': ' + error;
      if (groups.length === 0) return h('div', { className: 'times-status' }, t('modelsEmpty') || 'No providers available');
      const totalModels = groups.reduce((sum, g) => sum + (g.models ? g.models.length : 0), 0);
      if (totalModels === 0) return h('div', { className: 'times-status' }, t('modelsEmpty') || 'No models available') + ' (' + groups.length + ' provider(s), 0 models)';

      const current = Array.isArray(selected) && selected.length > 0 ? selected[0] : '';

      return h('select', {
        className: 'times-input times-select',
        value: current,
        disabled: disabled,
        onChange: (e) => onChange(e.target.value ? [e.target.value] : []),
        spellCheck: false,
      },
        h('option', { key: '__none', value: '' }, t('modelsNone') || '— none —'),
        groups.map((g) =>
          h('optgroup', { key: g.id, label: g.name || g.id },
            (g.models || []).map((m) =>
              h('option', { key: m.id, value: m.id }, m.name || m.id),
            ),
          ),
        ),
      );
    }

    function TimesFormRow({ useForm, form, t, describe, remote }) {
      const view = describe?.namespace('times-digest');
      const secrets = view?.secrets ?? [];
      const snapshot = useForm((v) => v);
      const value = snapshot?.value ?? {};
      const writable = snapshot?.writable !== false;
      const status = snapshot?.status;

      // Local draft state — the typed text is kept here, so the async
      // remote round-trip never resets the input mid-typing.
      const [draft, setDraft] = React.useState({});

      const getValue = (field) => draft[field] !== undefined ? draft[field] : (value[field] ?? '');
      const setField = (field, v) => {
        setDraft((d) => ({ ...d, [field]: v }));
        if (!writable) return;
        form.set(field, v).catch(() => {});
      };
      const clearDraft = (field) => setDraft((d) => { const next = { ...d }; delete next[field]; return next; });

      const arrayValue = (field) => {
        const v = draft[field] !== undefined ? draft[field] : value[field];
        return Array.isArray(v) ? v.join(', ') : (v ?? '');
      };
      const setArray = (field, raw) => {
        setDraft((d) => ({ ...d, [field]: raw }));
        if (!writable) return;
        const parts = raw.split(',').map((s) => s.trim()).filter(Boolean);
        form.set(field, parts).catch(() => {});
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
          h(TextInput, { value: getValue('recipient'), onChange: (v) => setField('recipient', v), placeholder: 'you@example.com', disabled: !writable }),
        ),
        h(Field, { key: 'provider', label: t('emailProvider') },
          h('select', {
            className: 'times-input',
            value: getValue('emailProvider') || 'smtp',
            disabled: !writable,
            onChange: (e) => setField('emailProvider', e.target.value),
          },
            Object.keys(PROVIDER_LABELS.en).map((p) =>
              h('option', { key: p, value: p }, providerLabel(document.documentElement.lang || 'en', p)),
            ),
          ),
        ),

        // Provider-specific fields — shown only for the selected provider
        getValue('emailProvider') === 'smtp' ? h('div', { key: 'smtp' },
          h(Field, { key: 'smtpHost', label: t('smtpHost') },
            h(TextInput, { value: getValue('smtpHost'), onChange: (v) => setField('smtpHost', v), placeholder: 'smtp.brevo.com', disabled: !writable }),
          ),
          h(Field, { key: 'smtpPort', label: t('smtpPort') },
            h(TextInput, { value: getValue('smtpPort'), onChange: (v) => setField('smtpPort', v), placeholder: '587', disabled: !writable }),
          ),
          h(Field, { key: 'smtpLogin', label: t('smtpLogin') },
            h(TextInput, { value: getValue('smtpLogin'), onChange: (v) => setField('smtpLogin', v), disabled: !writable }),
          ),
          h(Field, { key: 'smtpSender', label: t('smtpSenderEmail') },
            h(TextInput, { value: getValue('smtpSenderEmail'), onChange: (v) => setField('smtpSenderEmail', v), placeholder: 'you@example.com', disabled: !writable }),
          ),
          h(Field, { key: 'smtpPassword', label: t('smtpPassword'), hint: t('smtpPasswordHint') },
            h('div', { className: 'times-secret-wrap' },
              h(SecretInput, { configured: secretsMap.smtpPassword === true, value: getValue('smtpPassword'), onChange: (v) => setField('smtpPassword', v), disabled: !writable }),
              h('span', { className: 'times-secret-status' }, secretsMap.smtpPassword === true ? t('configured') : t('notConfigured')),
            ),
          ),
        ) : null,
        getValue('emailProvider') === 'brevo-api' ? h('div', { key: 'brevo' },
          h(Field, { key: 'brevoSender', label: t('brevoSenderEmail') },
            h(TextInput, { value: getValue('brevoSenderEmail'), onChange: (v) => setField('brevoSenderEmail', v), placeholder: 'you@example.com', disabled: !writable }),
          ),
          h(Field, { key: 'brevoApiKey', label: t('brevoApiKey'), hint: t('brevoApiKeyHint') },
            h('div', { className: 'times-secret-wrap' },
              h(SecretInput, { configured: secretsMap.brevoApiKey === true, value: getValue('brevoApiKey'), onChange: (v) => setField('brevoApiKey', v), disabled: !writable }),
              h('span', { className: 'times-secret-status' }, secretsMap.brevoApiKey === true ? t('configured') : t('notConfigured')),
              h('button', { key: 'testKeyBtn', type: 'button', className: 'times-test-key-btn', onClick: () => { window.alert(t('testKeyButtonHint')); } }, t('testKeyButton')),
            ),
          ),
        ) : null,
        getValue('emailProvider') === 'webhook' ? h('div', { key: 'webhook' },
          h(Field, { key: 'webhookUrl', label: t('webhookUrl') },
            h(TextInput, { value: getValue('webhookUrl'), onChange: (v) => setField('webhookUrl', v), placeholder: 'https://example.com/webhook', disabled: !writable }),
          ),
          h(Field, { key: 'webhookAuth', label: t('webhookAuthHeader'), hint: t('webhookAuthHeaderHint') },
            h('div', { className: 'times-secret-wrap' },
              h(SecretInput, { configured: secretsMap.webhookAuthHeader === true, value: getValue('webhookAuthHeader'), onChange: (v) => setField('webhookAuthHeader', v), disabled: !writable }),
              h('span', { className: 'times-secret-status' }, secretsMap.webhookAuthHeader === true ? t('configured') : t('notConfigured')),
            ),
          ),
        ) : null,

        h(Field, { key: 'timezone', label: t('timezone'), hint: t('timezoneHint') },
          h(TextInput, { value: getValue('timezone'), onChange: (v) => setField('timezone', v), placeholder: 'Europe/Moscow', disabled: !writable }),
        ),
        h(Field, { key: 'rateLimit', label: t('rateLimitSeconds') },
          h(TextInput, { type: 'number', value: getValue('rateLimitSeconds') ?? '', onChange: (v) => setField('rateLimitSeconds', Number(v) || 0), placeholder: '3600', disabled: !writable }),
        ),

        h(Section, { key: 's', title: t('sectionSchedule') }),
        h(Field, { key: 'autoSchedule', label: t('autoSchedule'), hint: t('autoScheduleHint') },
          h('input', {
            type: 'checkbox',
            checked: getValue('autoSchedule') === true,
            disabled: !writable,
            onChange: (e) => setField('autoSchedule', e.target.checked),
          }),
        ),
        h(Field, { key: 'delTime', label: t('deliveryTime'), hint: t('deliveryTimeHint') },
          h(TextInput, { value: getValue('deliveryTime'), onChange: (v) => setField('deliveryTime', v), placeholder: '10:00', disabled: !writable }),
        ),

        h(Section, { key: 'sub', title: t('sectionSubscription') }),
        h(Field, { key: 'threadName', label: t('threadName'), hint: t('threadNameHint') },
          h(TextInput, { value: getValue('threadName'), onChange: (v) => setField('threadName', v), placeholder: 'Times digest', disabled: !writable }),
        ),
        h(Field, { key: 'sources', label: t('sources'), hint: t('sourcesHint') },
          h(TextInput, { value: arrayValue('sources'), onChange: (v) => setArray('sources', v), placeholder: 'Habr, ArXiv, GitHub', disabled: !writable }),
        ),
        h(Field, { key: 'topics', label: t('topics'), hint: t('topicsHint') },
          h(TextInput, { value: arrayValue('topics'), onChange: (v) => setArray('topics', v), placeholder: 'llm, agents, harness', disabled: !writable }),
        ),
        h(Field, { key: 'models', label: t('models'), hint: t('modelsHint') },
          h(ModelsPicker, { selected: Array.isArray(draft.models) ? draft.models : (Array.isArray(value.models) ? value.models : []), onChange: (next) => setField('models', next), disabled: !writable, t: t, remote: remote }),
        ),
      );
    }

    function TimesSection({ renderSlot }) {

      return h('div', { className: 'times-section' }, renderSlot('times-digest.item', {}));
    }

    return {
      inject: ['slots', 'locale', 'configForms', 'remote', 'remote.session'],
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
              remote: ctx.remote,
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
.times-input { padding: 7px 10px; font-size: 13px; border: 1px solid var(--dsw-alias-border-l2, #d0d0d0); border-radius: 6px; background: var(--dsw-alias-surface, #1e1e1e); color: var(--dsw-alias-label-primary, #e0e0e0); font-family: inherit; width: 100%; box-sizing: border-box; }
.times-input::placeholder { color: var(--dsw-alias-label-secondary, #888); }
.times-input:disabled { opacity: .6; cursor: not-allowed; }
.times-input[type=checkbox] { width: 16px; height: 16px; accent-color: var(--dsw-alias-accent, #247bbf); }
.times-input:focus { outline: 2px solid var(--dsw-alias-accent, #247bbf); outline-offset: -1px; }
.times-select { appearance: none; -webkit-appearance: none; padding-right: 28px; background-image: linear-gradient(45deg, transparent 50%, var(--dsw-alias-label-secondary, #888) 50%), linear-gradient(135deg, var(--dsw-alias-label-secondary, #888) 50%, transparent 50%); background-position: calc(100% - 16px) 50%, calc(100% - 11px) 50%; background-size: 5px 5px, 5px 5px; background-repeat: no-repeat; cursor: pointer; }
.times-secret-wrap { display: flex; gap: 10px; align-items: center; }
.times-secret-wrap .times-input { flex: 1; }
.times-secret-status { font-size: 12px; color: var(--dsw-alias-label-secondary, #888); min-width: 90px; }
.times-test-key-btn { font-size: 12px; padding: 4px 10px; border: 1px solid var(--dsw-alias-border, #444); border-radius: 6px; background: var(--dsw-alias-surface-hover, #2a2a2a); color: var(--dsw-alias-label-primary, #eee); cursor: pointer; white-space: nowrap; }
.times-test-key-btn:hover { background: var(--dsw-alias-surface-active, #333); }
.times-status { color: var(--dsw-alias-label-secondary, #888); padding: 12px 0; font-size: 13px; }
`;
          document.head.appendChild(tag);
          return () => tag.remove();
        }, 'times-digest: styles');
      },
    };
  },
});
