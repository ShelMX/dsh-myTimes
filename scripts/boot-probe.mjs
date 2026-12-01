// Boot probe: load the plugin through cordis with stub services. No profile writes.
import { Context } from '@deepseek-ai/cordis';
import * as plugin from '../index.js';

const calls = { settingsConfigured: 0, skillsRegistered: 0, toolsRegistered: 0, scheduleList: 0, scheduleCreate: 0, scheduleEdit: 0, scheduleDelete: 0 };

const root = new Context();
root.provide('settings', {
  configure: () => { calls.settingsConfigured++; },
});
root.provide('skills', {
  register: () => { calls.skillsRegistered++; return () => {}; },
});
root.provide('tools', {
  register: () => { calls.toolsRegistered++; return () => {}; },
});
root.provide('subprocess', {
  resolveExecutable: async (cmd) => cmd,
  spawn: async () => { throw new Error('spawn not expected in probe'); },
});
root.provide('schedule', {
  list: async () => { calls.scheduleList++; return { items: [], total: 0, shown: 0, limit: 500, offset: 0 }; },
  create: async () => { calls.scheduleCreate++; return { id: 'stub' }; },
  edit: async () => { calls.scheduleEdit++; return { id: 'stub' }; },
  delete: async () => { calls.scheduleDelete++; },
});

const config = {
  recipient: 'probe@example.com',
  dataDir: '/tmp/times-probe-data',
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

console.log('Config schema vendor:', plugin.Config?.['~standard']?.vendor ?? 'MISSING');
const fiber = root.plugin({ apply: plugin.apply, Config: plugin.Config, inject: plugin.inject }, config);
await fiber;

const failures = [];
if (calls.settingsConfigured !== 1) failures.push(`settings.configure called ${calls.settingsConfigured} times (expected 1)`);
if (calls.skillsRegistered !== 1) failures.push(`skills.register called ${calls.skillsRegistered} times (expected 1)`);
if (calls.toolsRegistered !== 2) failures.push(`tools.register called ${calls.toolsRegistered} times (expected 2)`);
if (calls.scheduleList !== 1) failures.push(`schedule.list called ${calls.scheduleList} times (expected 1 on enable)`);
if (calls.scheduleDelete !== 0) failures.push(`schedule.delete called ${calls.scheduleDelete} times (expected 0 — nothing plugin-created in stub)`);

for (const [k, v] of Object.entries(calls)) console.log(`  ${k}: ${v}`);
if (failures.length) {
  console.error('PROBE FAILED:'); for (const f of failures) console.error('  -', f);
  process.exit(1);
}
console.log('PROBE OK');
process.exit(0);
