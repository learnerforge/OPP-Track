import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { build } from 'esbuild';
import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const repoRoot = fileURLToPath(new URL('..', import.meta.url));
const dir = mkdtempSync(join(tmpdir(), 'opptrack-api-generation-'));
const outfile = join(dir, 'opportunities.mjs');
const originalCwd = process.cwd();

try {
  await build({
    entryPoints: [join(repoRoot, 'api', 'opportunities.ts')],
    bundle: true,
    format: 'esm',
    platform: 'node',
    outfile,
    logLevel: 'silent',
  });

  const publicDir = join(dir, 'runtime', 'public', 'data');
  mkdirSync(publicDir, { recursive: true });
  const items = [{
    id: 'generation-test',
    title: 'Generation test opportunity',
    type: 'Job',
    source: 'Test',
    link: 'https://example.com/job',
    deadline: '',
    eligibility: '',
    tags: [],
    notes: '',
    date_added: '2026-12-25',
  }];
  const sha256 = createHash('sha256').update(JSON.stringify(items) + '\n').digest('hex');
  const publishedFile = `opportunities.${sha256.slice(0, 8)}.json`;
  writeFileSync(join(publicDir, publishedFile), JSON.stringify(items));
  writeFileSync(join(publicDir, 'manifest.json'), JSON.stringify({
    sha256,
    item_count: items.length,
    published_file: publishedFile,
    generated_at: '2026-12-25T00:00:00.000Z',
  }));

  process.chdir(join(dir, 'runtime'));
  delete process.env.BLOB_READ_WRITE_TOKEN;
  const { default: handler } = await import(pathToFileURL(outfile).href);

  function responseRecorder() {
    return {
      statusCode: 200,
      headers: {},
      body: undefined,
      status(code) { this.statusCode = code; return this; },
      setHeader(name, value) { this.headers[name] = value; return this; },
      json(body) { this.body = body; return this; },
      send(body) { this.body = body; return this; },
    };
  }

  const accepted = responseRecorder();
  await handler({ method: 'GET', query: { page: '1', page_size: '1', snapshot: sha256 } }, accepted);
  assert.equal(accepted.statusCode, 200);
  assert.equal(accepted.body.dataset_sha256, sha256);
  assert.equal(accepted.body.items.length, 1);

  const stale = responseRecorder();
  await handler({
    method: 'GET',
    query: { page: '1', page_size: '1', snapshot: '0'.repeat(64) },
  }, stale);
  assert.equal(stale.statusCode, 409);
  assert.equal(stale.body.error, 'snapshot_mismatch');

  const malformed = responseRecorder();
  await handler({ method: 'GET', query: { snapshot: 'not-a-checksum' } }, malformed);
  assert.equal(malformed.statusCode, 400);
  assert.equal(malformed.body.error, 'invalid_snapshot');

  console.log('PASS - API returns the pinned publication generation');
  console.log('PASS - API rejects stale snapshot requests with HTTP 409');
  console.log('PASS - API rejects malformed snapshot identifiers');
} finally {
  process.chdir(originalCwd);
  rmSync(dir, { recursive: true, force: true });
}
