import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { build } from 'esbuild';
import { mkdtempSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const repoRoot = fileURLToPath(new URL('..', import.meta.url));
const dir = mkdtempSync(join(tmpdir(), 'opptrack-app-data-'));
const outfile = join(dir, 'data.mjs');

try {
  await build({
    entryPoints: [join(repoRoot, 'app', 'src', 'data.ts')],
    bundle: true,
    format: 'esm',
    platform: 'browser',
    outfile,
    logLevel: 'silent',
  });
  const { verifyPublishedItems } = await import(pathToFileURL(outfile).href);
  const items = [{ title: 'Opportunity', type: 'Job' }];
  const canonical = JSON.stringify(items) + '\n';
  const sha256 = createHash('sha256').update(canonical, 'utf8').digest('hex');
  const manifest = {
    item_count: 1,
    type_histogram: { Job: 1 },
    per_source_counts: { Example: 1 },
    sha256,
    published_sha8: sha256.slice(0, 8),
    published_file: `opportunities.${sha256.slice(0, 8)}.json`,
    generated_at: '2026-12-25T00:00:00.000Z',
  };

  assert.equal(await verifyPublishedItems(manifest, items), true);
  assert.equal(await verifyPublishedItems({ ...manifest, item_count: 2 }, items), false);
  assert.equal(await verifyPublishedItems({ ...manifest, sha256: '0'.repeat(64) }, items), false);
  assert.equal(await verifyPublishedItems({ ...manifest, published_file: '../catalog.json' }, items), false);
  assert.equal(await verifyPublishedItems(manifest, { items }), false);

  console.log('PASS - valid static snapshot checksum and count are accepted');
  console.log('PASS - invalid count, checksum, filename and payload shape are rejected');
} finally {
  rmSync(dir, { recursive: true, force: true });
}
