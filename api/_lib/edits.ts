import type { OpportunityRecord } from './types.js';

/**
 * Shared edit overrides, stored as a single JSON document in Vercel Blob.
 *
 * The scraped dataset is read-only JSON in the repo — the pipeline overwrites
 * it every 8 hours. User edits therefore live *beside* it, keyed by the
 * opportunity's stable identity, and are merged over the catalog at read time.
 * A published scrape never destroys them. This document is private and is only
 * returned to a caller with a valid server-side session.
 *
 * Storage shape (one blob, `edits/catalog-edits.json`):
 *
 *   {
 *     "version": 1,
 *     "updated_at": "2026-10-21T…Z",
 *     "edits": {
 *       "<id>": { "fields": {...}, "updated_at": "...", "updated_by": "learnerforge" }
 *     }
 *   }
 *
 * Access is via a private Vercel Blob store. Vercel OIDC is preferred; a
 * server-only `BLOB_READ_WRITE_TOKEN` is supported for non-Vercel environments.
 */

export const EDITS_BLOB_PATH = 'edits/catalog-edits.json';

/** Field names a user is allowed to edit. Anything else is rejected. */
export const EDITABLE_FIELDS = [
  'title',
  'type',
  'link',
  'deadline',
  'location',
  'prize_pool',
  'eligibility',
  'notes',
] as const;

export type EditableField = (typeof EDITABLE_FIELDS)[number];

/** One stored override for one opportunity. */
export interface StoredEdit {
  fields: Partial<Record<EditableField, string>>;
  updated_at: string;
  updated_by: string;
}

/** The whole shared document. */
export interface EditDocument {
  version: number;
  updated_at: string;
  edits: Record<string, StoredEdit>;
}

export class EditsError extends Error {
  readonly code: string;
  constructor(message: string, code = 'edits_unavailable') {
    super(message);
    this.name = 'EditsError';
    this.code = code;
  }
}

export class EditsConflictError extends EditsError {
  constructor() {
    super('The edit document changed during this save. Refresh and retry.', 'edit_conflict');
    this.name = 'EditsConflictError';
  }
}

/** True when Blob credentials are configured for this deployment. */
export function blobConfigured(): boolean {
  return Boolean(
    process.env.BLOB_READ_WRITE_TOKEN ||
    (process.env.BLOB_STORE_ID && process.env.VERCEL_OIDC_TOKEN),
  );
}

const EMPTY: EditDocument = { version: 1, updated_at: '', edits: {} };

/** Module-scope cache so a warm lambda does not refetch per request. */
let cache: { doc: EditDocument; at: number } | null = null;
const CACHE_MS = 15_000;

/** Drop the in-process cache (after a write, so the next read sees it). */
export function invalidateEditsCache(): void {
  cache = null;
}

/**
 * Read the shared edit document.
 *
 * Never throws for a *missing* blob — that is the normal first-run state and
 * yields an empty document. A genuine transport/auth failure also degrades to
 * empty so that a Blob outage cannot take the catalog read path down with it.
 */
export async function loadEdits(): Promise<EditDocument> {
  if (cache && Date.now() - cache.at < CACHE_MS) return cache.doc;
  if (!blobConfigured()) return EMPTY;

  try {
    const { get } = await import('@vercel/blob');
    const blob = await get(EDITS_BLOB_PATH, { access: 'private', useCache: false });
    if (!blob) {
      cache = { doc: EMPTY, at: Date.now() };
      return EMPTY;
    }
    if (blob.statusCode !== 200 || !blob.stream) throw new EditsError('private blob read failed');
    const parsed = JSON.parse(await new Response(blob.stream).text()) as Partial<EditDocument>;
    const doc: EditDocument = {
      version: typeof parsed.version === 'number' ? parsed.version : 1,
      updated_at: typeof parsed.updated_at === 'string' ? parsed.updated_at : '',
      edits:
        parsed.edits && typeof parsed.edits === 'object'
          ? (parsed.edits as Record<string, StoredEdit>)
          : {},
    };
    cache = { doc, at: Date.now() };
    return doc;
  } catch {
    // Degrade rather than fail the read path.
    return EMPTY;
  }
}

/**
 * Read an edit document to use as a write baseline.
 *
 * Read endpoints may degrade to an empty overlay during a Blob outage. A save
 * must not: writing that empty overlay back would erase all prior edits.
 */
type WriteBaseline = { doc: EditDocument; etag: string | null };

/**
 * Read the latest private document and its ETag for a conditional write.
 * A save must not degrade to an empty overlay during a Blob outage.
 */
async function loadEditsForWrite(): Promise<WriteBaseline> {
  if (!blobConfigured()) {
    throw new EditsError('Private edit storage is not configured.', 'edits_not_configured');
  }

  try {
    const { get } = await import('@vercel/blob');
    const blob = await get(EDITS_BLOB_PATH, { access: 'private', useCache: false });
    if (!blob) return { doc: EMPTY, etag: null };
    if (blob.statusCode !== 200 || !blob.stream) throw new Error('private blob read failed');
    const parsed = JSON.parse(await new Response(blob.stream).text()) as Partial<EditDocument>;
    if (parsed.edits !== undefined && (!parsed.edits || typeof parsed.edits !== 'object')) {
      throw new Error('blob document has an invalid edits field');
    }
    return {
      doc: {
        version: typeof parsed.version === 'number' ? parsed.version : 1,
        updated_at: typeof parsed.updated_at === 'string' ? parsed.updated_at : '',
        edits: (parsed.edits as Record<string, StoredEdit> | undefined) ?? {},
      },
      etag: blob.blob.etag,
    };
  } catch (err) {
    if (err instanceof EditsError) throw err;
    throw new EditsError(
      `Could not read existing edits before saving: ${String((err as Error)?.message ?? err)}`,
    );
  }
}

/**
 * Persist one edit using an ETag compare-and-swap. Concurrent writers cannot
 * silently overwrite one another; a stale write returns an explicit conflict.
 */
export async function saveEdit(
  id: string,
  fields: Partial<Record<EditableField, string>>,
  updatedBy: string,
): Promise<EditDocument> {
  if (!blobConfigured()) {
    throw new EditsError('Private edit storage is not configured.', 'edits_not_configured');
  }

  const { put } = await import('@vercel/blob');
  const baseline = await loadEditsForWrite();
  const current = baseline.doc;
  const now = new Date().toISOString();

  const next: EditDocument = {
    version: current.version || 1,
    updated_at: now,
    edits: {
      ...current.edits,
      [id]: {
        fields: { ...(current.edits[id]?.fields ?? {}), ...fields },
        updated_at: now,
        updated_by: updatedBy,
      },
    },
  };

  try {
    await put(EDITS_BLOB_PATH, JSON.stringify(next, null, 2), {
      access: 'private',
      contentType: 'application/json',
      addRandomSuffix: false,
      allowOverwrite: baseline.etag !== null,
      ...(baseline.etag ? { ifMatch: baseline.etag } : {}),
    });
  } catch (error) {
    const candidate = error as { name?: string; statusCode?: number };
    if (candidate.name === 'BlobPreconditionFailedError' || candidate.statusCode === 412) {
      throw new EditsConflictError();
    }
    throw error;
  }

  cache = { doc: next, at: Date.now() };
  return next;
}

/**
 * Apply stored edits over a record, returning a new object.
 *
 * Only fields the user is allowed to change are applied, so a stale or
 * hand-crafted document can never inject arbitrary keys into the API output.
 */
export function applyEdit<T extends OpportunityRecord>(
  item: T,
  edit: StoredEdit | undefined,
): T {
  if (!edit || !edit.fields) return item;
  const merged: Record<string, unknown> = { ...item };
  for (const field of EDITABLE_FIELDS) {
    const value = edit.fields[field];
    if (typeof value === 'string') merged[field] = value;
  }
  merged.edited = true;
  merged.edited_at = edit.updated_at;
  return merged as T;
}

/** Identity of a record, matching /api/opportunities/[id] and the app. */
export function recordId(item: OpportunityRecord): string {
  return item.id ?? item.fingerprint ?? '';
}

/**
 * Apply every stored edit over a list of records.
 *
 * Use only when building an authenticated response. Public catalogue endpoints
 * must never merge this private document into their responses. Returns the
 * original array untouched when there are no edits at all.
 */
export function applyEdits<T extends OpportunityRecord>(
  items: T[],
  doc: EditDocument,
): T[] {
  const map = doc?.edits;
  if (!map || Object.keys(map).length === 0) return items;
  return items.map((item) => {
    const id = recordId(item);
    const edit = id ? map[id] : undefined;
    return edit ? applyEdit(item, edit) : item;
  });
}
