import assert from 'node:assert/strict';
import { assertHealthy } from '../scripts/assert-health.mjs';

const healthy = {
  ok: true,
  integrity: 'ok',
  item_count: 10,
  sha256: 'a'.repeat(64),
  generated_at: '2026-12-25T00:00:00.000Z',
};
assert.equal(assertHealthy(healthy), true);
assert.throws(() => assertHealthy({ ...healthy, ok: false }));
assert.throws(() => assertHealthy({ ...healthy, integrity: 'mismatch' }));
assert.throws(() => assertHealthy({ ...healthy, item_count: '10' }));
assert.throws(() => assertHealthy({ ...healthy, sha256: 'bad' }));
assert.throws(() => assertHealthy({ ...healthy, generated_at: 'invalid' }));
assert.throws(() => assertHealthy('not-json-object'));

console.log('PASS - production smoke check requires a valid, integrity-OK health payload');
