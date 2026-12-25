import assert from 'node:assert/strict';
import { build } from 'esbuild';
import { mkdtempSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const repoRoot = fileURLToPath(new URL('..', import.meta.url));
const dir = mkdtempSync(join(tmpdir(), 'opptrack-api-validation-'));
const outfile = join(dir, 'validate.mjs');

try {
  await build({
    entryPoints: [join(repoRoot, 'api', '_lib', 'validate.ts')],
    bundle: true,
    format: 'esm',
    platform: 'node',
    outfile,
    logLevel: 'silent',
  });
  const { OPPORTUNITY_TYPES, parseListParams, filterItems } = await import(pathToFileURL(outfile).href);

  assert.deepEqual(OPPORTUNITY_TYPES, [
    'Hackathon', 'Competition', 'Event', 'Internship', 'Job',
    'Scholarship', 'Fellowship', 'Course', 'Certification',
  ]);
  for (const type of OPPORTUNITY_TYPES) assert.equal(parseListParams({ type }).type, type);
  assert.throws(() => parseListParams({ type: 'Unknown' }));

  const records = [
    { title: 'Rolling job', type: 'Job', source: 'A', link: 'https://a.test', deadline: '' },
    { title: 'Rolling course', type: 'Course', source: 'A', link: 'https://a.test', deadline: '' },
    { title: 'Dated job', type: 'Job', source: 'A', link: 'https://a.test', deadline: '2027-01-01' },
  ];
  const params = parseListParams({ status: 'rolling', type: 'Job' });
  assert.deepEqual(filterItems(records, params).map((item) => item.title), ['Rolling job']);

  console.log('PASS - all nine API opportunity types are accepted');
  console.log('PASS - unknown opportunity types are rejected');
  console.log('PASS - rolling and type filters are intersected');
} finally {
  rmSync(dir, { recursive: true, force: true });
}
