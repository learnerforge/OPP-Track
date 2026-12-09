import { loadDataset, loadManifest, DatasetError } from './_lib/loadDataset.js';
import { CACHE, datasetUnavailable, fail, json, requireGet } from './_lib/respond.js';
import type { ApiRequest, ApiResponse } from './_lib/types.js';

/**
 * GET /api/health — deploy + data-freshness smoke (§11.4).
 * `{ok, item_count, sha256, published_sha8, generated_at, age_hours, fresh}` — no-store.
 */
export default function handler(req: ApiRequest, res: ApiResponse): unknown {
  if (!requireGet(req, res)) return;
  try {
    const ds = loadDataset();
    const man = loadManifest();
    const ageHours = Math.max(0, (Date.now() - Date.parse(man.generated_at)) / 3_600_000);

    // loadDataset() already hashes the canonical form (compact separators +
    // trailing LF), matching scripts/publish_dataset.py and
    // scripts/verify_published_data.py. Do not re-hash raw bytes here: that
    // reported a false mismatch on CRLF checkouts.
    const canonicalSha = ds.sha256;
    const canonicalSha8 = canonicalSha.slice(0, 8);

    const publishedSha8 = man.published_sha8 || man.sha8 || '';
    const manifestSha = man.sha256;

    // Truthful integrity: the canonical bytes, the manifest digest, the
    // published sha8 and the item count must all agree.
    const integrityOk =
      manifestSha === canonicalSha &&
      publishedSha8 === canonicalSha8 &&
      man.item_count === ds.items.length;

    if (!integrityOk) {
      json(
        res,
        200,
        {
          ok: false,
          integrity: 'mismatch',
          item_count: ds.items.length,
          manifest_item_count: man.item_count,
          canonical_sha8: canonicalSha8,
          published_sha8: publishedSha8,
          sha256: manifestSha,
          generated_at: man.generated_at,
          age_hours: Number(ageHours.toFixed(2)),
          fresh: ageHours < 12,
        },
        { cache: CACHE.health },
      );
      return;
    }

    json(
      res,
      200,
      {
        ok: true,
        integrity: 'ok',
        item_count: ds.items.length,
        sha256: manifestSha,
        published_sha8: publishedSha8,
        canonical_sha8: canonicalSha8,
        generated_at: man.generated_at,
        age_hours: Number(ageHours.toFixed(2)),
        fresh: ageHours < 12,
      },
      { cache: CACHE.health },
    );
  } catch (err) {
    if (err instanceof DatasetError) {
      datasetUnavailable(res);
      return;
    }
    fail(res, 500, 'internal_error', 'Unexpected error.');
  }
}
