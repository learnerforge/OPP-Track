import { loadDataset, DatasetError } from './_lib/loadDataset.js';
import {
  EDITABLE_FIELDS,
  EditsError,
  applyEdit,
  blobConfigured,
  loadEdits,
  recordId,
  saveEdit,
  type EditableField,
} from './_lib/edits.js';
import { CACHE, fail, json } from './_lib/respond.js';
import type { ApiRequest, ApiResponse } from './_lib/types.js';
import { OPPORTUNITY_TYPES, ParamError } from './_lib/validate.js';
import { authConfigured, isAuthenticated, isSameOrigin } from './_lib/session.js';

/**
 * /api/edits — the shared edit store for opportunities.
 *
 *   GET  → { edits: { <id>: {fields, updated_at, updated_by} }, configured }
 *   POST → body { id, fields } ; validates, writes the override, echoes it back.
 *
 * This is the ONLY write path in the API. Every other route is read-only by
 * design (`requireGet`), and the scraped dataset itself is never modified —
 * edits are stored beside it and merged over it at read time.
 *
 * Auth: the write endpoint requires a server-verified signed session cookie.
 * Login credentials and the signing key are server-only environment variables;
 * no edit secret is shipped to the browser.
 */

const MAX_FIELD_LENGTH = 500;

/** Validate and normalise the posted fields. Throws ParamError on bad input. */
function parseFields(input: unknown): Partial<Record<EditableField, string>> {
  if (!input || typeof input !== 'object' || Array.isArray(input)) {
    throw new ParamError('fields must be an object.');
  }
  const raw = input as Record<string, unknown>;
  const out: Partial<Record<EditableField, string>> = {};

  for (const key of Object.keys(raw)) {
    if (!(EDITABLE_FIELDS as readonly string[]).includes(key)) {
      throw new ParamError(`field '${key}' is not editable.`);
    }
  }
  for (const field of EDITABLE_FIELDS) {
    if (!(field in raw)) continue;
    const value = raw[field];
    if (typeof value !== 'string') throw new ParamError(`field '${field}' must be a string.`);
    const trimmed = value.trim();
    if (trimmed.length > MAX_FIELD_LENGTH) {
      throw new ParamError(`field '${field}' must be ${MAX_FIELD_LENGTH} characters or fewer.`);
    }
    if (field === 'deadline' && trimmed !== '' && !/^\d{4}-\d{2}-\d{2}$/.test(trimmed)) {
      throw new ParamError('deadline must be YYYY-MM-DD or empty.');
    }
    if (field === 'type' && !(OPPORTUNITY_TYPES as readonly string[]).includes(trimmed)) {
      throw new ParamError(`type must be one of: ${OPPORTUNITY_TYPES.join(', ')}.`);
    }
    if (field === 'link' && trimmed !== '' && !/^https?:\/\/\S+$/i.test(trimmed)) {
      throw new ParamError('link must be an http(s) URL or empty.');
    }
    if (field === 'title' && trimmed === '') {
      throw new ParamError('title cannot be empty.');
    }
    out[field] = trimmed;
  }

  if (Object.keys(out).length === 0) throw new ParamError('no editable fields were provided.');
  return out;
}

export default async function handler(req: ApiRequest, res: ApiResponse): Promise<unknown> {
  const method = (req.method ?? 'GET').toUpperCase();

  try {
    if (method === 'GET' || method === 'HEAD') {
      if (!authConfigured()) {
        fail(res, 503, 'auth_not_configured', 'Server-side authentication is not configured.');
        return;
      }
      if (!isAuthenticated(req)) {
        fail(res, 401, 'unauthorized', 'A valid login session is required.');
        return;
      }
      const doc = await loadEdits();
      json(res, 200, { edits: doc.edits, updated_at: doc.updated_at, configured: blobConfigured() }, {
        cache: CACHE.health,
      });
      return;
    }

    if (method !== 'POST') {
      res.setHeader('Allow', 'GET, HEAD, POST');
      fail(res, 405, 'method_not_allowed', `Method ${method} is not allowed.`);
      return;
    }

    if (!isSameOrigin(req)) {
      fail(res, 403, 'forbidden_origin', 'Cross-origin requests are not allowed.');
      return;
    }
    // Fail closed when server-side authentication is missing or the session is invalid.
    if (!authConfigured()) {
      fail(res, 503, 'auth_not_configured', 'Server-side authentication is not configured.');
      return;
    }
    if (!isAuthenticated(req)) {
      fail(res, 401, 'unauthorized', 'A valid login session is required.');
      return;
    }

    const body = (req.body ?? {}) as Record<string, unknown>;
    const id = typeof body.id === 'string' ? body.id.trim() : '';
    if (!id) throw new ParamError('id is required.');
    if (id.length > 128) throw new ParamError('id is too long.');

    // The id must name a real opportunity: this stops the store being used as
    // arbitrary blob space by anyone who has the token.
    const ds = loadDataset();
    const target = ds.items.find((it) => recordId(it) === id);
    if (!target) {
      fail(res, 404, 'not_found', 'No opportunity with that id.');
      return;
    }

    const fields = parseFields(body.fields);
    const updatedBy = typeof body.updated_by === 'string' ? body.updated_by.slice(0, 64) : 'unknown';
    const doc = await saveEdit(id, fields, updatedBy);

    json(res, 200, {
      ok: true,
      id,
      edit: doc.edits[id],
      item: applyEdit(target, doc.edits[id]),
    }, { cache: CACHE.health });
  } catch (err) {
    if (err instanceof ParamError) {
      fail(res, 400, err.code, err.message);
      return;
    }
    if (err instanceof EditsError) {
      const status = err.code === 'edits_not_configured' ? 503 : err.code === 'edit_conflict' ? 409 : 502;
      fail(res, status, err.code, err.message);
      return;
    }
    if (err instanceof DatasetError) {
      fail(res, 503, 'dataset_unavailable', 'The dataset is not available right now.');
      return;
    }
    fail(res, 500, 'internal_error', 'Unexpected error.');
  }
}
