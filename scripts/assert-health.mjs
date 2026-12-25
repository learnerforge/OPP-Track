#!/usr/bin/env node
/**
 * Fail a deployment smoke check unless /api/health confirms catalogue integrity.
 * Reads one JSON response from stdin; never prints response secrets or headers.
 */
export function assertHealthy(payload) {
  if (!payload || typeof payload !== 'object' || Array.isArray(payload)) {
    throw new Error('health response must be a JSON object');
  }
  if (payload.ok !== true || payload.integrity !== 'ok') {
    throw new Error('health endpoint did not confirm catalogue integrity');
  }
  if (
    !Number.isSafeInteger(payload.item_count) ||
    payload.item_count < 0 ||
    typeof payload.sha256 !== 'string' ||
    !/^[a-f0-9]{64}$/i.test(payload.sha256) ||
    typeof payload.generated_at !== 'string' ||
    !Number.isFinite(Date.parse(payload.generated_at))
  ) {
    throw new Error('health response is missing valid publication metadata');
  }
  return true;
}

if (import.meta.url === `file://${process.argv[1]}`) {
  let input = '';
  for await (const chunk of process.stdin) input += chunk;
  try {
    assertHealthy(JSON.parse(input));
    process.stdout.write('Production health check passed: published catalogue integrity is OK.\\n');
  } catch (error) {
    process.stderr.write(`Production health check failed: ${error.message}\\n`);
    process.exitCode = 1;
  }
}
