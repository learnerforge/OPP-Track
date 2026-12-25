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
  const { csvCell, toCsv, fold } = await import(pathToFileURL(outfile).href);

  for (const marker of ['=', '+', '-', '@', '\t=', '\r@']) {
    const cell = csvCell(marker);
    assert.ok(cell.startsWith("'") || cell.startsWith("\"'"), `expected formula marker to be neutralized: ${JSON.stringify(marker)}`);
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

  const unicodeLine = `SUMMARY:${'తెలుగు😀'.repeat(20)}`;
  const folded = fold(unicodeLine);
  const foldedLines = folded.split('\r\n');
  assert.ok(foldedLines.length > 1);
  assert.ok(foldedLines.every((line) => Buffer.byteLength(line, 'utf8') <= 75));
  assert.ok(foldedLines.slice(1).every((line) => line.startsWith(' ')));
  assert.equal(
    foldedLines.map((line, index) => index === 0 ? line : line.slice(1)).join(''),
    unicodeLine,
  );
  assert.ok(fold('A'.repeat(75)).split('\r\n').every((line) => Buffer.byteLength(line, 'utf8') <= 75));
  console.log('PASS - ICS folding respects the 75-octet limit without splitting Unicode');
} finally {
  rmSync(dir, { recursive: true, force: true });
}
