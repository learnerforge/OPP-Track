import { createHash } from 'node:crypto';
import { readFileSync, statSync } from 'node:fs';
import path from 'node:path';
import type { OpportunityRecord } from './types.js';

/**
 * Dataset access. Reads `data/scraped_opportunities.json` once per cold start
 * and caches in module scope. Also exposes `loadManifest()` reading
 * `data/manifest.json` (written by the publish pipeline, companion E3);
 * when absent it degrades by deriving sha256 + count from the canonical file.
 * Paths resolve from `process.cwd()` (repo root on Vercel).
 */

export class DatasetError extends Error {
  constructor() {
    super('dataset unavailable');
    this.name = 'DatasetError';
  }
}

export interface Dataset {
  items: OpportunityRecord[];
  sha256: string;
  mtime: Date;
}

let datasetCache: Dataset | null = null;

function assertManifestMatchesDataset(items: OpportunityRecord[], sha256: string): void {
  const manifestPath = path.join(process.cwd(), 'data', 'manifest.json');
  let raw: Buffer;
  try {
    raw = readFileSync(manifestPath);
  } catch (err) {
    if ((err as NodeJS.ErrnoException)?.code === 'ENOENT') return;
    throw new DatasetError();
  }

  let parsed: unknown;
  try {
    parsed = JSON.parse(raw.toString('utf8'));
  } catch {
    throw new DatasetError();
  }
  if (!parsed || typeof parsed !== 'object' || Array.isArray(parsed)) {
    throw new DatasetError();
  }

  const manifest = parsed as {
    sha256?: unknown;
    item_count?: unknown;
    published_file?: unknown;
  };
  if (
    typeof manifest.sha256 !== 'string' ||
    typeof manifest.item_count !== 'number' ||
    typeof manifest.published_file !== 'string' ||
    !manifest.published_file ||
    path.basename(manifest.published_file) !== manifest.published_file ||
    manifest.sha256 !== sha256 ||
    manifest.item_count !== items.length
  ) {
    throw new DatasetError();
  }

  // The API must serve only a version that the public static app can also
  // resolve. The private manifest alone is not a completed publication: the
  // public manifest pointer is deliberately written last by publish_dataset.py.
  const publicDir = path.join(process.cwd(), 'public', 'data');
  let publicRaw: Buffer;
  try {
    publicRaw = readFileSync(path.join(publicDir, 'manifest.json'));
    statSync(path.join(publicDir, manifest.published_file));
  } catch {
    throw new DatasetError();
  }

  let publicParsed: unknown;
  try {
    publicParsed = JSON.parse(publicRaw.toString('utf8'));
  } catch {
    throw new DatasetError();
  }
  if (!publicParsed || typeof publicParsed !== 'object' || Array.isArray(publicParsed)) {
    throw new DatasetError();
  }
  const publicManifest = publicParsed as {
    sha256?: unknown;
    item_count?: unknown;
    published_file?: unknown;
  };
  if (
    publicManifest.sha256 !== manifest.sha256 ||
    publicManifest.item_count !== manifest.item_count ||
    publicManifest.published_file !== manifest.published_file
  ) {
    throw new DatasetError();
  }
}

export function loadDataset(): Dataset {
  if (datasetCache) return datasetCache;
  const file = path.join(process.cwd(), 'data', 'scraped_opportunities.json');
  let raw: Buffer;
  let mtime: Date;
  try {
    raw = readFileSync(file);
    mtime = statSync(file).mtime;
  } catch {
    throw new DatasetError();
  }
  let items: unknown;
  try {
    items = JSON.parse(raw.toString('utf8'));
  } catch {
    throw new DatasetError();
  }
  if (!Array.isArray(items)) throw new DatasetError();
  // Hash the canonical form (compact separators + trailing LF), matching
  // scripts/publish_dataset.py and scripts/verify_published_data.py. Hashing
  // raw bytes would report a false mismatch on CRLF checkouts.
  const canonical = JSON.stringify(items) + '\n';
  const sha256 = createHash('sha256').update(canonical, 'utf8').digest('hex');
  assertManifestMatchesDataset(items as OpportunityRecord[], sha256);
  datasetCache = {
    items: items as OpportunityRecord[],
    sha256,
    mtime,
  };
  return datasetCache;
}

export interface Manifest {
  sha256: string;
  sha8: string;
  /** The sha8 the manifest says was published (`published_sha8`), else sha256[:8]. */
  published_sha8: string;
  item_count: number;
  generated_at: string;
  /** 'manifest' when data/manifest.json existed, 'derived' when recomputed on the fly. */
  origin: 'manifest' | 'derived';
}

let manifestCache: Manifest | null = null;

export function loadManifest(): Manifest {
  if (manifestCache) return manifestCache;
  const ds = loadDataset();
  const derived: Manifest = {
    sha256: ds.sha256,
    sha8: ds.sha256.slice(0, 8),
    published_sha8: ds.sha256.slice(0, 8),
    item_count: ds.items.length,
    generated_at: ds.mtime.toISOString(),
    origin: 'derived',
  };
  try {
    const file = path.join(process.cwd(), 'data', 'manifest.json');
    const raw = readFileSync(file);
    const stat = statSync(file);
    const parsed = JSON.parse(raw.toString('utf8')) as Partial<Manifest>;
    if (typeof parsed.sha256 === 'string' && typeof parsed.item_count === 'number') {
      manifestCache = {
        sha256: parsed.sha256,
        sha8: parsed.sha256.slice(0, 8),
        published_sha8:
          typeof parsed.published_sha8 === 'string' && parsed.published_sha8
            ? parsed.published_sha8
            : parsed.sha256.slice(0, 8),
        item_count: parsed.item_count,
        generated_at:
          typeof parsed.generated_at === 'string' && parsed.generated_at
            ? parsed.generated_at
            : stat.mtime.toISOString(),
        origin: 'manifest',
      };
    }
  } catch {
    // degrade to derived
  }
  manifestCache ??= derived;
  return manifestCache;
}
