import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

const packageJson = JSON.parse(readFileSync(new URL('../package.json', import.meta.url), 'utf8'));
assert.equal(packageJson.scripts['publish:data'], 'python scripts/publish_dataset.py');
assert.ok(!packageJson.scripts['publish:data'].includes('--with-seeds'));
console.log('PASS - publish:data uses the supported publisher CLI without disabled legacy seed writes');
