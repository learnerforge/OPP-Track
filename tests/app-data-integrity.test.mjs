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
  const { verifyPublishedItems, loadCatalog } = await import(pathToFileURL(outfile).href);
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

  const originalFetch = globalThis.fetch;
  const pageOne = [{ title: 'Page one' }];
  const pageTwo = [{ title: 'Page two' }];
  const generationA = 'a'.repeat(64);
  const generationB = 'b'.repeat(64);
  const calls = [];
  try {
    globalThis.fetch = async (url) => {
      calls.push(String(url));
      if (String(url).includes('/data/manifest.json')) return { ok: false, status: 404 };
      if (String(url).includes('page=1')) {
        return { ok: true, json: async () => ({ items: pageOne, total_pages: 2, dataset_sha256: generationA }) };
      }
      return { ok: true, json: async () => ({ items: pageTwo, dataset_sha256: generationB }) };
    };
    await assert.rejects(loadCatalog(), /mixed publication generation/);
    assert.ok(calls.some((url) => url.includes(`snapshot=${generationA}`)));
    console.log('PASS - API fallback pins later pages and rejects mixed publication generations');

    calls.length = 0;
    globalThis.fetch = async (url) => {
      calls.push(String(url));
      if (String(url).includes('/data/manifest.json')) return { ok: false, status: 404 };
      if (String(url).includes('page=1')) {
        return { ok: true, json: async () => ({ items: pageOne, total_pages: 2, dataset_sha256: generationA }) };
      }
      return { ok: true, json: async () => ({ items: pageTwo, dataset_sha256: generationA }) };
    };
    const loaded = await loadCatalog();
    assert.deepEqual(loaded.items, [...pageOne, ...pageTwo]);
    assert.equal(loaded.origin, 'api-fallback');
    console.log('PASS - API fallback accepts pages from one consistent publication generation');
  } finally {
    globalThis.fetch = originalFetch;
  }
} finally {
  rmSync(dir, { recursive: true, force: true });
}
