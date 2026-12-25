import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { build } from 'esbuild';
import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const repoRoot = fileURLToPath(new URL('..', import.meta.url));
const dir = mkdtempSync(join(tmpdir(), 'opptrack-dataset-test-'));
const outfile = join(dir, 'loadDataset.mjs');
const originalCwd = process.cwd();

try {
  await build({
    entryPoints: [join(repoRoot, 'api', '_lib', 'loadDataset.ts')],
    bundle: true,
    format: 'esm',
    platform: 'node',
    outfile,
    logLevel: 'silent',
  });

  const runtime = join(dir, 'runtime');
  const dataDir = join(runtime, 'data');
  const publicDir = join(runtime, 'public', 'data');
  mkdirSync(dataDir, { recursive: true });
  mkdirSync(publicDir, { recursive: true });

  const publishedItems = [{
    title: 'Last approved opportunity',
    type: 'Hackathon',
    source: 'Test',
    link: 'https://example.com/approved',
    deadline: '',
  }];
  const unapprovedItems = [{
    title: 'Unapproved candidate',
    type: 'Job',
    source: 'Test',
    link: 'https://example.com/candidate',
    deadline: '',
  }];
  writeFileSync(join(dataDir, 'scraped_opportunities.json'), JSON.stringify(unapprovedItems, null, 2));
  writeFileSync(join(dataDir, 'manifest.json'), JSON.stringify({
    sha256: '0'.repeat(64),
    item_count: unapprovedItems.length,
  }));

  const canonical = JSON.stringify(publishedItems) + '\n';
  const sha256 = createHash('sha256').update(canonical, 'utf8').digest('hex');
  const publishedFile = `opportunities.${sha256.slice(0, 8)}.json`;
  writeFileSync(join(publicDir, publishedFile), JSON.stringify(publishedItems, null, 2));
  const publicManifest = {
    sha256,
    sha8: sha256.slice(0, 8),
    published_sha8: sha256.slice(0, 8),
    item_count: publishedItems.length,
    generated_at: '2026-12-24T00:00:00.000Z',
    published_file: publishedFile,
  };
  writeFileSync(join(publicDir, 'manifest.json'), JSON.stringify(publicManifest));

  process.chdir(runtime);
  const published = await import(`${pathToFileURL(outfile).href}?published`);
  const dataset = published.loadDataset();
  assert.deepEqual(dataset.items, publishedItems);
  assert.notDeepEqual(dataset.items, unapprovedItems);
  assert.equal(dataset.sha256, sha256);
  assert.deepEqual(published.loadManifest().sha256, sha256);
  console.log('PASS - API serves the last published snapshot, not an unapproved canonical candidate');

  writeFileSync(join(publicDir, 'manifest.json'), JSON.stringify({
    ...publicManifest,
    sha256: 'f'.repeat(64),
  }));
  const pointerMismatch = await import(`${pathToFileURL(outfile).href}?pointer-mismatch`);
  assert.throws(
    () => pointerMismatch.loadDataset(),
    (error) => error instanceof pointerMismatch.DatasetError,
  );
  console.log('PASS - API rejects a public manifest checksum that differs from its asset');

  writeFileSync(join(publicDir, 'manifest.json'), JSON.stringify({
    ...publicManifest,
    item_count: publishedItems.length + 1,
  }));
  const countMismatch = await import(`${pathToFileURL(outfile).href}?count-mismatch`);
  assert.throws(
    () => countMismatch.loadDataset(),
    (error) => error instanceof countMismatch.DatasetError,
  );
  console.log('PASS - API rejects a public manifest item-count mismatch');

  writeFileSync(join(publicDir, 'manifest.json'), JSON.stringify(publicManifest));
  writeFileSync(join(publicDir, publishedFile), JSON.stringify(unapprovedItems, null, 2));
  const assetMismatch = await import(`${pathToFileURL(outfile).href}?asset-mismatch`);
  assert.throws(
    () => assetMismatch.loadDataset(),
    (error) => error instanceof assetMismatch.DatasetError,
  );
  console.log('PASS - API rejects a corrupted immutable public asset');

  process.chdir(repoRoot);
  const checkedIn = await import(`${pathToFileURL(outfile).href}?checked-in`);
  const actual = checkedIn.loadDataset();
  assert.ok(actual.items.length > 0);
  assert.equal(actual.items.length, checkedIn.loadManifest().item_count);
  console.log('PASS - API can load the checked-in published snapshot');

  // Return to the isolated runtime: the imported module resolves its public
  // directory from process.cwd(), just like the serverless function runtime.
  process.chdir(runtime);
  // A warm module instance must notice an atomic public-manifest pointer change.
  const refreshedItems = [{
    title: 'Newly published job',
    type: 'Job',
    source: 'Test',
    link: 'https://example.com/new-job',
    deadline: '',
  }];
  const refreshedCanonical = JSON.stringify(refreshedItems) + '\n';
  const refreshedSha = createHash('sha256').update(refreshedCanonical, 'utf8').digest('hex');
  const refreshedFile = `opportunities.${refreshedSha.slice(0, 8)}.json`;
  writeFileSync(join(publicDir, refreshedFile), JSON.stringify(refreshedItems, null, 2));
  writeFileSync(join(publicDir, 'manifest.json'), JSON.stringify({
    sha256: refreshedSha,
    sha8: refreshedSha.slice(0, 8),
    published_sha8: refreshedSha.slice(0, 8),
    item_count: refreshedItems.length,
    generated_at: '2026-12-25T00:00:00.000Z',
    published_file: refreshedFile,
  }));
  assert.deepEqual(published.loadDataset().items, refreshedItems);
  console.log('PASS - warm API module refreshes when the published manifest changes');

  console.log('\n6 API publication-integrity checks passed.');
} finally {
  process.chdir(originalCwd);
  rmSync(dir, { recursive: true, force: true });
}
