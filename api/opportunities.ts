import { loadDataset, DatasetError } from './_lib/loadDataset.js';
import { applyEdits, EditsError, loadEdits } from './_lib/edits.js';
import { CACHE, datasetUnavailable, fail, json, requireGet } from './_lib/respond.js';
import type { ApiRequest, ApiResponse } from './_lib/types.js';
import { ParamError, filterItems, parseListParams, sortItems } from './_lib/validate.js';

/**
 * GET /api/opportunities — filtered + paginated reads over the full dataset (§11.4).
 * Params: q, type, source, tag, status=rolling, deadline_within (days), sort, page, page_size.
 * Returns {items, page, page_size, total, total_pages}.
 *
 * Stored user edits are merged over the records before filtering so an edited
 * deadline/prize sorts and filters by its edited value, not the scraped one.
 */
export default async function handler(req: ApiRequest, res: ApiResponse): Promise<unknown> {
  if (!requireGet(req, res)) return;
  try {
    const params = parseListParams(req.query);
    const rawSnapshot = req.query?.snapshot;
    const requestedSnapshot = Array.isArray(rawSnapshot) ? rawSnapshot[0] : rawSnapshot;
    if (requestedSnapshot !== undefined && !/^[a-f0-9]{64}$/i.test(requestedSnapshot)) {
      fail(res, 400, 'invalid_snapshot', 'snapshot must be a 64-character SHA-256 checksum.');
      return;
    }
    const ds = loadDataset();
    if (requestedSnapshot !== undefined && requestedSnapshot.toLowerCase() !== ds.sha256) {
      fail(res, 409, 'snapshot_mismatch', 'The requested publication generation is no longer available. Restart catalogue loading.');
      return;
    }
    const edits = await loadEdits();
    const merged = applyEdits(ds.items, edits);
    const filtered = sortItems(filterItems(merged, params), params);
    const total = filtered.length;
    const total_pages = Math.max(1, Math.ceil(total / params.pageSize));
    const start = (params.page - 1) * params.pageSize;
    const items = filtered.slice(start, start + params.pageSize);
    json(res, 200, {
      items,
      page: params.page,
      page_size: params.pageSize,
      total,
      total_pages,
      dataset_sha256: ds.sha256,
    }, {
      cache: CACHE.dataset,
    });
  } catch (err) {
    if (err instanceof ParamError) {
      fail(res, 400, err.code, err.message);
      return;
    }
    if (err instanceof DatasetError) {
      datasetUnavailable(res);
      return;
    }
    if (err instanceof EditsError) {
      fail(res, 503, err.code, 'Opportunity edits are temporarily unavailable.');
      return;
    }
    fail(res, 500, 'internal_error', 'Unexpected error.');
  }
}
