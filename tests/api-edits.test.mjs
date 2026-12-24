import assert from 'node:assert/strict';
import { build } from 'esbuild';
import { mkdtempSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const repoRoot = fileURLToPath(new URL('..', import.meta.url));
const dir = mkdtempSync(join(tmpdir(), 'opptrack-edits-test-'));
const outfile = join(dir, 'edits.mjs');

try {
  await build({
    entryPoints: [join(repoRoot, 'api', '_lib', 'edits.ts')],
    bundle: true,
    format: 'esm',
    platform: 'node',
    external: ['@vercel/blob'],
    outfile,
    logLevel: 'silent',
  });

  const {
    EditsError,
    invalidateEditsCache,
    loadEditsFromReader,
    parseEditDocument,
  } = await import(pathToFileURL(outfile).href);

  let checks = 0;
  async function check(label, fn) {
    invalidateEditsCache();
    await fn();
    checks += 1;
    console.log(`PASS - ${label}`);
  }

  await check('missing blob is the only read state treated as empty', async () => {
    const doc = await loadEditsFromReader(async () => null);
    assert.deepEqual(doc.edits, {});
    assert.equal(doc.version, 1);
  });

  await check('valid empty edit document remains a valid empty state', async () => {
    const doc = await loadEditsFromReader(async () => ({
      version: 1,
      updated_at: '',
      edits: {},
    }));
    assert.deepEqual(doc.edits, {});
  });

  await check('valid stored edits are preserved', async () => {
    const expected = {
      version: 1,
      updated_at: '2026-12-24T00:00:00.000Z',
      edits: {
        abc123: {
          fields: { title: 'Corrected title' },
          updated_at: '2026-12-24T00:00:00.000Z',
          updated_by: 'admin',
        },
      },
    };
    const doc = await loadEditsFromReader(async () => expected);
    assert.deepEqual(doc, expected);
  });

  for (const status of [401, 403, 500, 503]) {
    await check(`HTTP ${status} storage failure is not converted to empty edits`, async () => {
      await assert.rejects(
        loadEditsFromReader(async () => {
          throw new Error(`blob fetch failed (${status})`);
        }),
        (error) => error instanceof EditsError && error.code === 'edits_unavailable',
      );
    });
  }

  await check('network failure is surfaced as EditsError', async () => {
    await assert.rejects(
      loadEditsFromReader(async () => {
        throw new TypeError('fetch failed');
      }),
      (error) => error instanceof EditsError && error.code === 'edits_unavailable',
    );
  });

  await check('malformed document root is rejected', async () => {
    assert.throws(
      () => parseEditDocument([]),
      (error) => error instanceof EditsError && error.code === 'edits_invalid_document',
    );
  });

  await check('malformed edits map is rejected', async () => {
    assert.throws(
      () => parseEditDocument({ version: 1, edits: [] }),
      (error) => error instanceof EditsError && error.code === 'edits_invalid_document',
    );
  });

  console.log(`\n${checks} edit-storage checks passed.`);
} finally {
  rmSync(dir, { recursive: true, force: true });
}
