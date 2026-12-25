import assert from 'node:assert/strict';
import { build } from 'esbuild';
import { mkdtempSync, readFileSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const repoRoot = fileURLToPath(new URL('..', import.meta.url));
const dir = mkdtempSync(join(tmpdir(), 'opptrack-health-test-'));
const outfile = join(dir, 'sourceHealth.mjs');

try {
  await build({
    entryPoints: [join(repoRoot, 'api', '_lib', 'sourceHealth.ts')],
    bundle: true,
    format: 'esm',
    platform: 'node',
    outfile,
    logLevel: 'silent',
  });
  const { parseSourceHealth } = await import(pathToFileURL(outfile).href);

  const current = parseSourceHealth({
    generated_at: '2026-12-24T00:00:00Z',
    total_items: 12,
    sources: {
      Devfolio: { status: 'ok', items: 8, time_s: 1.2 },
      NPTEL: { status: 'blocked', items: 0 },
    },
  });
  assert.deepEqual(current, {
    Devfolio: { status: 'ok', items: 8, time_s: 1.2 },
    NPTEL: { status: 'blocked', items: 0, time_s: null },
  });
  console.log('PASS - parses current object-based source health report');

  assert.equal(
    parseSourceHealth({
      total_items: 12,
      dataset_sha256: 'f'.repeat(64),
      sources: { Devfolio: { status: 'ok', items: 8, time_s: 1 } },
    }, 12, '0'.repeat(64)),
    null,
  );
  console.log('PASS - rejects source health bound to a different dataset checksum');

  const checkedIn = JSON.parse(readFileSync(join(repoRoot, 'data', 'scraper_health.json'), 'utf8'));
  const publishedManifest = JSON.parse(readFileSync(join(repoRoot, 'public', 'data', 'manifest.json'), 'utf8'));
  const checkedInHealth = parseSourceHealth(checkedIn, publishedManifest.item_count, publishedManifest.sha256);
  if (checkedIn.total_items !== publishedManifest.item_count || checkedIn.dataset_sha256 !== publishedManifest.sha256) {
    assert.equal(checkedInHealth, null);
  } else {
    assert.ok(checkedInHealth && Object.keys(checkedInHealth).length > 0);
  }
  console.log('PASS - checked-in health is exposed only when it matches the published generation');

  const legacy = parseSourceHealth([
    { source: 'Coursera', status: 'ok', items: 4, time_s: 2 },
  ]);
  assert.deepEqual(legacy, {
    Coursera: { status: 'ok', items: 4, time_s: 2 },
  });
  console.log('PASS - remains compatible with legacy array-based health report');
  assert.equal(
    parseSourceHealth([{ source: 'Coursera', status: 'ok', items: 4, time_s: 2 }], 12, '0'.repeat(64)),
    null,
  );
  console.log('PASS - suppresses legacy health when a published generation must be verified');

  assert.equal(parseSourceHealth({ generated_at: 'now' }), null);
  assert.equal(parseSourceHealth(null), null);
  console.log('PASS - unknown or malformed health shapes are not reported as empty success');

  console.log('\n5 source-health parser checks passed.');
} finally {
  rmSync(dir, { recursive: true, force: true });
}
