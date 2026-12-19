import { authConfigured, createSessionCookie, isSameOrigin, verifyCredentials } from '../_lib/session.js';
import { CACHE, fail, json } from '../_lib/respond.js';
import type { ApiRequest, ApiResponse } from '../_lib/types.js';

export default function handler(req: ApiRequest, res: ApiResponse): unknown {
  if ((req.method ?? 'GET').toUpperCase() !== 'POST') {
    res.setHeader('Allow', 'POST');
    return fail(res, 405, 'method_not_allowed', 'Only POST is allowed.');
  }
  if (!isSameOrigin(req)) {
    return fail(res, 403, 'forbidden_origin', 'Cross-origin requests are not allowed.');
  }
  if (!authConfigured()) {
    return fail(res, 503, 'auth_not_configured', 'Server-side authentication is not configured.');
  }
  const body = req.body;
  if (!body || typeof body !== 'object' || Array.isArray(body)) {
    return fail(res, 400, 'invalid_body', 'A username and password are required.');
  }
  const input = body as Record<string, unknown>;
  const username = typeof input.username === 'string' ? input.username : '';
  const password = typeof input.password === 'string' ? input.password : '';
  if (!username || !password || username.length > 200 || password.length > 1024) {
    return fail(res, 400, 'invalid_credentials', 'A valid username and password are required.');
  }
  if (!verifyCredentials(username, password)) {
    return fail(res, 401, 'unauthorized', 'Invalid username or password.');
  }
  res.setHeader('Set-Cookie', createSessionCookie());
  return json(res, 200, { authenticated: true }, { cache: CACHE.health });
}
