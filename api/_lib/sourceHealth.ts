/** Parse current and legacy scraper-health report shapes. */

export interface SourceHealth {
  status: string;
  items: number | null;
  time_s: number | null;
}

function normalizeEntry(value: unknown): SourceHealth {
  const entry = value && typeof value === 'object' && !Array.isArray(value)
    ? value as Record<string, unknown>
    : {};
  return {
    status: typeof entry.status === 'string' ? entry.status : 'UNKNOWN',
    items: typeof entry.items === 'number' ? entry.items : null,
    time_s: typeof entry.time_s === 'number' ? entry.time_s : null,
  };
}

/**
 * The current writer emits { sources: { [source]: { status, items, time_s } } }.
 * Older snapshots used an array of { source, status, items, time_s } entries.
 * Unknown shapes return null instead of pretending that health is empty.
 */
export function parseSourceHealth(value: unknown, expectedItemCount?: number, expectedSha256?: string): Record<string, SourceHealth> | null {
  const result: Record<string, SourceHealth> = {};

  if (Array.isArray(value)) {
    // Legacy arrays carry no dataset checksum/count, so they cannot be safely
    // displayed beside a generation-bound published catalogue.
    if (typeof expectedItemCount === 'number' || typeof expectedSha256 === 'string') return null;
    for (const item of value) {
      if (!item || typeof item !== 'object' || Array.isArray(item)) continue;
      const entry = item as Record<string, unknown>;
      if (typeof entry.source !== 'string' || !entry.source) continue;
      result[entry.source] = normalizeEntry(entry);
    }
    return result;
  }

  if (!value || typeof value !== 'object') return null;
  const report = value as Record<string, unknown>;
  if (
    typeof expectedItemCount === 'number' &&
    typeof report.total_items === 'number' &&
    report.total_items !== expectedItemCount
  ) {
    return null;
  }
  if (
    typeof expectedSha256 === 'string' &&
    typeof report.dataset_sha256 === 'string' &&
    report.dataset_sha256 !== expectedSha256
  ) {
    return null;
  }
  const sources = report.sources;
  if (!sources || typeof sources !== 'object' || Array.isArray(sources)) return null;

  for (const [source, entry] of Object.entries(sources)) {
    if (!source) continue;
    result[source] = normalizeEntry(entry);
  }
  return result;
}
