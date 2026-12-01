// Real run probe: load the plugin with the REAL subprocess service, call the
// times.pipeline tool for stage=collect. No email, no schedule creation.
import { Context } from '@deepseek-ai/cordis';
import * as plugin from '../index.js';

const tools = new Map();
const skills = new Map();
const root = new Context();
root.provide('settings', { configure: () => {} });
root.provide('skills', { register: (s) => { skills.set(s.name, s); return () => {}; } });
root.provide('tools', { register: (t) => { tools.set(t.name, t); return () => {}; } });
// Service constructor self-registers as 'subprocess' in the root context.
import SubprocessLocal from '@deepseek-ai/dsh-subprocess-local';
new SubprocessLocal(root);
root.provide('schedule', {
  list: async () => ({ items: [], shown: 0, total: 0, limit: 500, offset: 0 }),
  create: async () => ({ id: 'stub' }),
  edit: async () => ({ id: 'stub' }),
});

const DATA_DIR = '/tmp/times-run-data';
const config = {
  recipient: '',
  dataDir: DATA_DIR,
  emailProvider: 'none',
  timezone: 'Europe/Moscow',
  productionTime: '06:00',
  deliveryTime: '10:00',
  autoSchedule: false,
  rateLimitSeconds: 30,
  topics: [],
  sources: [],
  pythonPath: 'python3',
};

const fiber = root.plugin({ apply: plugin.apply, Config: plugin.Config, inject: plugin.inject }, config);
await fiber;

console.log('tools registered:', [...tools.keys()].join(', '));
console.log('skills registered:', [...skills.keys()].join(', '));

const pipeline = tools.get('times.pipeline');
if (!pipeline) { console.error('times.pipeline not registered'); process.exit(1); }
const result = await pipeline.execute({ stage: 'run', date: '2026-11-30' }, { signal: new AbortController().signal });
console.log('pipeline exitCode:', result.exitCode, '| stdout tail:', result.stdout.split('\n').slice(-3).join(' | '));

const status = tools.get('times.status');
const statusResult = await status.execute({ date: '2026-11-30' }, { signal: new AbortController().signal });
console.log('times.status exists:', statusResult.exists, '| keys:', Object.keys(statusResult.state).join(','));
