import { EditsError, loadEdits } from './_lib/edits.js';
import { CACHE, fail, json } from './_lib/respond.js';
import type { ApiRequest, ApiResponse } from './_lib/types.js';

/**
 * Shared edit overlay endpoint.
 *
 * GET keeps previously saved overlays readable. POST is deliberately disabled
 * until the project has server-side authentication and authorization. A
 * credential embedded in a Vite bundle is public and must never authorize
 * administrative writes.
 */
export default async function handler(req: ApiRequest, res: ApiResponse): Promise<unknown> {
  const method = (req.method ?? 'GET').toUpperCase();

  if (method === 'GET' || method === 'HEAD') {
    try {
      const doc = await loadEdits();
      json(
        res,
        200,
        { edits: doc.edits, updated_at: doc.updated_at, configured: false },
        { cache: CACHE.health },
      );
    } catch (err) {
      if (err instanceof EditsError) {
        fail(res, 503, err.code, 'Shared edit data is temporarily unavailable.');
      } else {
        fail(res, 500, 'internal_error', 'Unexpected error.');
      }
    }
    return;
  }

  if (method !== 'POST') {
    res.setHeader('Allow', 'GET, HEAD, POST');
    fail(res, 405, 'method_not_allowed', `Method ${method} is not allowed.`);
    return;
  }

  fail(
    res,
    503,
    'admin_auth_unavailable',
    'Shared editing is temporarily disabled pending server-side authentication.',
  );
}
