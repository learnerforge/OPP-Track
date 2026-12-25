import assert from 'node:assert/strict';
import { build } from 'esbuild';
import { mkdtempSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const repoRoot = fileURLToPath(new URL('..', import.meta.url));
const dir = mkdtempSync(join(tmpdir(), 'opptrack-export-test-'));
const outfile = join(dir, 'export.mjs');

try {
  await build({
    entryPoints: [join(repoRoot, 'api', 'export.ts')],
    bundle: true,
    format: 'esm',
    platform: 'node',
    outfile,
    logLevel: 'silent',
  });
  const { csvCell, toCsv } = await import(pathToFileURL(outfile).href);

  for (const marker of ['=', '+', '-', '@', '\\t=', '\\r@']) {
    assert.ok(csvCell(marker).startsWith("'"), `expected formula marker to be neutralized: ${JSON.stringify(marker)}`);
  }
  assert.equal(csvCell('Normal opportunity'), 'Normal opportunity');
  assert.equal(csvCell('A, "quoted" title'), '"A, ""quoted"" title"');

  const csv = toCsv([{
    title: '=HYPERLINK("https://attacker.test","click")',
    type: 'Event',
    source: 'external',
    link: 'https://example.test',
    deadline: '',
    eligibility: '+cmd',
    tags: [],
    notes: '',
    date_added: '2026-12-25',
  }]);
  assert.ok(csv.includes("'=HYPERLINK"));
  assert.ok(csv.includes("'+cmd"));
  console.log('PASS - formula-leading CSV cells are exported as literal text');
  console.log('PASS - standard CSV quoting is preserved');
} finally {
  rmSync(dir, { recursive: true, force: true });
}
