import { createHash } from 'node:crypto';
import { readFileSync, statSync } from 'node:fs';
import path from 'node:path';
import type { OpportunityRecord } from './types.js';

/**
 * API reads the same immutable public snapshot as the static application.
 * The mutable canonical file is a publisher input, not a serving source. This
 * keeps API and static pages on one generation while a candidate is promoted
 * or a publication is incomplete.
 */

export class DatasetError extends Error {
  constructor() {
    super('published dataset unavailable');
    this.name = 'DatasetError';
  }
}

export interface Dataset {
  items: OpportunityRecord[];
  sha256: string;
  mtime: Date;
}

export interface Manifest {
  sha256: string;
  sha8: string;
  published_sha8: string;
  item_count: number;
  generated_at: string;
  origin: 'manifest';
}

interface Publication {
  dataset: Dataset;
  manifest: Manifest;
  manifestRaw: string;
}

let publicationCache: Publication | null = null;

function loadPublication(): Publication {
  const publicDir = path.join(process.cwd(), 'public', 'data');
  let manifestRaw: Buffer;
  try {
    manifestRaw = readFileSync(path.join(publicDir, 'manifest.json'));
  } catch {
    throw new DatasetError();
  }

  const manifestText = manifestRaw.toString('utf8');
  if (publicationCache && publicationCache.manifestRaw === manifestText) return publicationCache;

  let parsed: unknown;
  try {
    parsed = JSON.parse(manifestText);
  } catch {
    throw new DatasetError();
  }
  if (!parsed || typeof parsed !== 'object' || Array.isArray(parsed)) {
    throw new DatasetError();
  }

  const rawManifest = parsed as {
    sha256?: unknown;
    sha8?: unknown;
    published_sha8?: unknown;
    item_count?: unknown;
    generated_at?: unknown;
    published_file?: unknown;
  };
  if (
    typeof rawManifest.sha256 !== 'string' ||
    !/^[a-f0-9]{64}$/i.test(rawManifest.sha256) ||
    typeof rawManifest.item_count !== 'number' ||
    !Number.isInteger(rawManifest.item_count) ||
    rawManifest.item_count < 0 ||
    typeof rawManifest.published_file !== 'string' ||
    !rawManifest.published_file ||
    path.basename(rawManifest.published_file) !== rawManifest.published_file
  ) {
    throw new DatasetError();
  }

  const assetPath = path.join(publicDir, rawManifest.published_file);
  let assetRaw: Buffer;
  let mtime: Date;
  try {
    assetRaw = readFileSync(assetPath);
    mtime = statSync(assetPath).mtime;
  } catch {
    throw new DatasetError();
  }

  let items: unknown;
  try {
    items = JSON.parse(assetRaw.toString('utf8'));
  } catch {
    throw new DatasetError();
  }
  if (!Array.isArray(items)) throw new DatasetError();

  // Match publish_dataset.py: hash compact JSON with a trailing LF.
  const canonical = JSON.stringify(items) + '\n';
  const sha256 = createHash('sha256').update(canonical, 'utf8').digest('hex');
  if (sha256 !== rawManifest.sha256 || items.length !== rawManifest.item_count) {
    throw new DatasetError();
  }

  const manifest: Manifest = {
    sha256,
    sha8: typeof rawManifest.sha8 === 'string' ? rawManifest.sha8 : sha256.slice(0, 8),
    published_sha8:
      typeof rawManifest.published_sha8 === 'string' && rawManifest.published_sha8
        ? rawManifest.published_sha8
        : sha256.slice(0, 8),
    item_count: items.length,
    generated_at:
      typeof rawManifest.generated_at === 'string' && rawManifest.generated_at
        ? rawManifest.generated_at
        : mtime.toISOString(),
    origin: 'manifest',
  };

  publicationCache = {
    dataset: { items: items as OpportunityRecord[], sha256, mtime },
    manifest,
    manifestRaw: manifestText,
  };
  return publicationCache;
}

export function loadDataset(): Dataset {
  return loadPublication().dataset;
}

export function loadManifest(): Manifest {
  return loadPublication().manifest;
}
