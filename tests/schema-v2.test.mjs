import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = resolve(fileURLToPath(new URL('..', import.meta.url)));
const dir = mkdtempSync(join(tmpdir(), 'opptrack-schema-v2-'));
const validator = join(root, 'scripts', 'validate-data.mjs');

function record(overrides = {}) {
  return {
    id: 'schema-v2-test',
    fingerprint: 'schema-v2-fingerprint',
    title: 'Student AI Internship',
    type: 'Internship',
    source: 'Fixture',
    link: 'https://example.test/jobs/1',
    deadline: '',
    eligibility: 'See source listing',
    notes: '',
    date_added: '2026-12-28',
    tags: [],
    location: 'Remote',
    ...overrides,
  };
}

function validate(items) {
  const path = join(dir, 'dataset.json');
  writeFileSync(path, JSON.stringify(items));
  return spawnSync(process.execPath, [validator, path], { cwd: root, encoding: 'utf8' });
}

try {
  const validV2 = record({
    participation_mode: 'online',
    location_mode: 'online',
    country: '',
    state: '',
    city: '',
    venue: '',
    eligibility_regions: ['India'],
  });
  const valid = validate([validV2]);
  assert.equal(valid.status, 0, valid.stdout + valid.stderr);

  const invalidMode = validate([record({
    participation_mode: 'remote',
    location_mode: 'remote',
    country: '',
    state: '',
    city: '',
    venue: '',
    eligibility_regions: [],
  })]);
  assert.notEqual(invalidMode.status, 0);
  assert.match(invalidMode.stdout + invalidMode.stderr, /invalid participation_mode/);

  const mismatchedAlias = validate([record({
    participation_mode: 'online',
    location_mode: 'offline',
    country: '',
    state: '',
    city: '',
    venue: '',
    eligibility_regions: [],
  })]);
  assert.notEqual(mismatchedAlias.status, 0);
  assert.match(mismatchedAlias.stdout + mismatchedAlias.stderr, /legacy alias must match/);

  const missingStructuredField = validate([record({
    participation_mode: 'unknown',
    location_mode: 'unknown',
    state: '',
    city: '',
    venue: '',
    eligibility_regions: [],
  })]);
  assert.notEqual(missingStructuredField.status, 0);
  assert.match(missingStructuredField.stdout + missingStructuredField.stderr, /country.*must be a string/);

  const legacy = validate([record()]);
  assert.equal(legacy.status, 0, legacy.stdout + legacy.stderr);

  console.log('PASS - schema v2 participation/geography fields validate');
  console.log('PASS - invalid mode, alias mismatch and missing fields are rejected');
  console.log('PASS - legacy records remain backward compatible');
} finally {
  rmSync(dir, { recursive: true, force: true });
}
