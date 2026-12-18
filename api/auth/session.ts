import { isAuthenticated } from '../_lib/session.js';
import { CACHE, fail, json } from '../_lib/respond.js';
import type { ApiRequest, ApiResponse } from '../_lib/types.js';

export default function handler(req: ApiRequest, res: ApiResponse): unknown {
  if ((req.method ?? 'GET').toUpperCase() !== 'GET') {
    res.setHeader('Allow', 'GET');
    return fail(res, 405, 'method_not_allowed', 'Only GET is allowed.');
  }
  return json(res, 200, { authenticated: isAuthenticated(req) }, { cache: CACHE.health });
}
