import { build } from 'esbuild';
import { mkdtempSync, rmSync, readFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { pathToFileURL } from 'node:url';
import { randomBytes, scryptSync } from 'node:crypto';

const root = process.cwd();
const dir = mkdtempSync(join(tmpdir(), 'opptrack-session-test-'));
const outfile = join(dir, 'session.mjs');
await build({
  entryPoints: [join(root, 'api', '_lib', 'session.ts')],
  bundle: true,
  format: 'esm',
  platform: 'node',
  target: 'node26',
  outfile,
  logLevel: 'silent',
});
const session = await import(pathToFileURL(outfile).href);

const original = {
  username: process.env.OPP_TRACK_USERNAME,
  hash: process.env.OPP_TRACK_PASSWORD_HASH,
  salt: process.env.OPP_TRACK_PASSWORD_SALT,
  secret: process.env.OPP_TRACK_SESSION_SECRET,
};
const password = 'test-only-strong-password';
const salt = randomBytes(16);
process.env.OPP_TRACK_USERNAME = 'test-admin';
process.env.OPP_TRACK_PASSWORD_SALT = salt.toString('hex');
process.env.OPP_TRACK_PASSWORD_HASH = scryptSync(password, salt, 64).toString('hex');
process.env.OPP_TRACK_SESSION_SECRET = randomBytes(32).toString('hex');

let failures = 0;
let checks = 0;
function check(label, condition) {
  checks++;
  console.log(`${condition ? 'PASS' : 'FAIL'} - ${label}`);
  if (!condition) failures++;
}

const now = 1_800_000_000_000;
check('server auth configuration is complete', session.authConfigured());
check('valid credentials authenticate', session.verifyCredentials('test-admin', password));
check('wrong password is rejected', !session.verifyCredentials('test-admin', 'wrong'));
check('wrong username is rejected', !session.verifyCredentials('other', password));
check('same-origin request is accepted', session.isSameOrigin({ headers: { origin: 'https://opptrack.example', host: 'opptrack.example' } }));
check('cross-origin request is rejected', !session.isSameOrigin({ headers: { origin: 'https://attacker.example', host: 'opptrack.example' } }));
check('scheme downgrade is rejected behind HTTPS proxy', !session.isSameOrigin({ headers: { origin: 'http://opptrack.example', host: 'opptrack.example', 'x-forwarded-proto': 'https' } }));
check('missing origin is rejected for state-changing requests', !session.isSameOrigin({ headers: { host: 'opptrack.example' } }));

const setCookie = session.createSessionCookie(now);
const cookiePair = setCookie.split(';')[0];
const req = { headers: { cookie: cookiePair } };
check('session cookie is HttpOnly, Secure, and SameSite=Lax', /HttpOnly/.test(setCookie) && /Secure/.test(setCookie) && /SameSite=Lax/.test(setCookie));
check('valid signed session is accepted', session.isAuthenticated(req, now + 1000));
check('expired session is rejected', !session.isAuthenticated(req, now + 8 * 24 * 60 * 60 * 1000));
const tamperedPair = cookiePair.slice(0, -1) + (cookiePair.endsWith('0') ? '1' : '0');
check('tampered session is rejected', !session.isAuthenticated({ headers: { cookie: tamperedPair } }, now + 1000));
check('logout cookie expires immediately', /Max-Age=0/.test(session.clearSessionCookie()));

const browserAuth = readFileSync(join(root, 'app', 'src', 'auth.ts'), 'utf8');
const browserData = readFileSync(join(root, 'app', 'src', 'data.ts'), 'utf8');
const editApi = readFileSync(join(root, 'api', 'edits.ts'), 'utf8');
const blobAdapter = readFileSync(join(root, 'api', '_lib', 'edits.ts'), 'utf8');
const publicListApi = readFileSync(join(root, 'api', 'opportunities.ts'), 'utf8');
const publicSingleApi = readFileSync(join(root, 'api', 'opportunities', '[id].ts'), 'utf8');
check('browser auth contains no hardcoded password digest', !browserAuth.includes('PASSWORD_SHA256') && !browserAuth.includes('cb74af387f52c1a879faa59cd011283c906699475b94faba08fece94b57ff1fb'));
check('frontend does not embed the edit API token', !browserData.includes('VITE_EDITS_TOKEN') && !browserData.includes('x-edits-token'));
check('edit reads and writes require a verified server session', (editApi.split('isAuthenticated(req)').length - 1) >= 2);
check('edit document uses private Blob access only', blobAdapter.includes("access: 'private'") && !blobAdapter.includes("access: 'public'"));
check('edit writes use ETag compare-and-swap', blobAdapter.includes('ifMatch: baseline.etag') && blobAdapter.includes('allowOverwrite: baseline.etag !== null'));
check('stale concurrent writes return HTTP 409', editApi.includes("err.code === 'edit_conflict' ? 409 : 502"));
check('public opportunity APIs do not merge private edits', !publicListApi.includes('loadEdits') && !publicListApi.includes('applyEdits') && !publicSingleApi.includes('loadEdits') && !publicSingleApi.includes('applyEdit'));

for (const [key, value] of Object.entries(original)) {
  const envKey = ({ username: 'OPP_TRACK_USERNAME', hash: 'OPP_TRACK_PASSWORD_HASH', salt: 'OPP_TRACK_PASSWORD_SALT', secret: 'OPP_TRACK_SESSION_SECRET' })[key];
  if (value === undefined) delete process.env[envKey];
  else process.env[envKey] = value;
}
rmSync(dir, { recursive: true, force: true });
console.log(`\n${checks - failures}/${checks} checks passed`);
if (failures) process.exit(1);
