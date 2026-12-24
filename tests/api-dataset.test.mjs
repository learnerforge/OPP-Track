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

  const dataDir = join(dir, 'runtime', 'data');
  mkdirSync(dataDir, { recursive: true });
  const items = [{
    title: 'Verified opportunity',
    type: 'Hackathon',
    source: 'Test',
    link: 'https://example.com/opportunity',
    deadline: '',
  }];
  writeFileSync(join(dataDir, 'scraped_opportunities.json'), JSON.stringify(items, null, 2));

  process.chdir(join(dir, 'runtime'));
  const canonical = JSON.stringify(items) + '\n';
  const sha256 = createHash('sha256').update(canonical, 'utf8').digest('hex');

  writeFileSync(join(dataDir, 'manifest.json'), JSON.stringify({
    sha256: '0'.repeat(64),
    item_count: items.length,
  }));

  const mismatched = await import(`${pathToFileURL(outfile).href}?mismatch`);
  assert.throws(
    () => mismatched.loadDataset(),
    (error) => error instanceof mismatched.DatasetError,
  );
  console.log('PASS - API refuses a canonical dataset whose manifest checksum differs');

  writeFileSync(join(dataDir, 'manifest.json'), JSON.stringify({
    sha256,
    item_count: items.length,
  }));

  const valid = await import(`${pathToFileURL(outfile).href}?valid`);
  const dataset = valid.loadDataset();
  assert.equal(dataset.sha256, sha256);
  assert.equal(dataset.items.length, items.length);
  console.log('PASS - API serves a dataset when manifest checksum and item count match');

  writeFileSync(join(dataDir, 'manifest.json'), JSON.stringify({
    sha256,
    item_count: items.length + 1,
  }));

  const countMismatch = await import(`${pathToFileURL(outfile).href}?count-mismatch`);
  assert.throws(
    () => countMismatch.loadDataset(),
    (error) => error instanceof countMismatch.DatasetError,
  );
  console.log('PASS - API refuses a dataset when manifest item count differs');

  console.log('\n3 API dataset-integrity checks passed.');
} finally {
  process.chdir(originalCwd);
  rmSync(dir, { recursive: true, force: true });
}
