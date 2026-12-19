import { clearSessionCookie, isSameOrigin } from '../_lib/session.js';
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
  res.setHeader('Set-Cookie', clearSessionCookie());
  return json(res, 200, { authenticated: false }, { cache: CACHE.health });
}
