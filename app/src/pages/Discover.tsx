import { useEffect, useState, type FormEvent } from "react";
import Nav from "../components/Nav";
import type { Opportunity } from "../data";

const CATEGORIES = [
  "All categories",
  "Hackathon",
  "Internship",
  "Competition",
  "Certification",
  "Scholarship",
  "Fellowship",
  "Event",
] as const;

interface CatalogResponse {
  items: Opportunity[];
  page: number;
  page_size: number;
  total: number;
  total_pages: number;
}

interface ManifestResponse {
  item_count?: number;
  generated_at?: string;
  type_histogram?: Record<string, number>;
}

function formatDate(value?: string): string {
  if (!value) return "No deadline listed";
  const parsed = new Date(`${value.slice(0, 10)}T00:00:00`);
  if (Number.isNaN(parsed.getTime())) return "Date needs review";
  return new Intl.DateTimeFormat("en-IN", {
    day: "numeric",
    month: "short",
    year: "numeric",
  }).format(parsed);
}

function categoryStyle(category: string): string {
  switch (category) {
    case "Hackathon": return "bg-violet-50 text-violet-800";
    case "Internship": return "bg-blue-50 text-blue-800";
    case "Scholarship": return "bg-emerald-50 text-emerald-800";
    case "Fellowship": return "bg-amber-50 text-amber-900";
    case "Competition": return "bg-rose-50 text-rose-800";
    case "Certification": return "bg-cyan-50 text-cyan-900";
    default: return "bg-stone-100 text-stone-700";
  }
}

/** Public, paginated discovery feed. It never downloads the full catalogue. */
export default function Discover() {
  const [draftQuery, setDraftQuery] = useState("");
  const [query, setQuery] = useState("");
  const [category, setCategory] = useState<(typeof CATEGORIES)[number]>("All categories");
  const [cityDraft, setCityDraft] = useState("");
  const [city, setCity] = useState("");
  const [mode, setMode] = useState<"all" | "online" | "offline" | "hybrid">("all");
  const [page, setPage] = useState(1);
  const [catalog, setCatalog] = useState<CatalogResponse | null>(null);
  const [manifest, setManifest] = useState<ManifestResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const controller = new AbortController();
    fetch("/data/manifest.json", { signal: controller.signal, cache: "no-cache" })
      .then((response) => response.ok ? response.json() : null)
      .then((value: ManifestResponse | null) => {
        if (value) setManifest(value);
      })
      .catch(() => undefined);
    return () => controller.abort();
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    const params = new URLSearchParams({
      page: String(page),
      page_size: "24",
      sort: "deadline_asc",
    });
    if (query) params.set("q", query);
    if (category !== "All categories") params.set("type", category);
    if (city) params.set("city", city);
    if (mode !== "all") params.set("mode", mode);

    setLoading(true);
    setError(null);
    fetch(`/api/opportunities?${params.toString()}`, {
      signal: controller.signal,
      headers: { Accept: "application/json" },
    })
      .then(async (response) => {
        if (!response.ok) {
          throw new Error(`Catalogue request failed (HTTP ${response.status}).`);
        }
        return response.json() as Promise<CatalogResponse>;
      })
      .then((payload) => {
        if (!payload || !Array.isArray(payload.items)) {
          throw new Error("The catalogue returned an unexpected response.");
        }
        setCatalog(payload);
      })
      .catch((reason: unknown) => {
        if (reason instanceof DOMException && reason.name === "AbortError") return;
        setError(reason instanceof Error ? reason.message : "Unable to load opportunities.");
      })
      .finally(() => { if (!controller.signal.aborted) setLoading(false); });

    return () => controller.abort();
  }, [category, city, mode, page, query]);

  function submitSearch(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setPage(1);
    setQuery(draftQuery.trim());
    setCity(cityDraft.trim());
  }

  function changeCategory(value: (typeof CATEGORIES)[number]) {
    setCategory(value);
    setPage(1);
  }

  const count = catalog?.total ?? 0;
  const totalPages = catalog?.total_pages ?? 1;
  const snapshotTime = manifest?.generated_at ? Date.parse(manifest.generated_at) : Number.NaN;
  const snapshotIsStale = Number.isFinite(snapshotTime) && Date.now() - snapshotTime > 7 * 24 * 60 * 60 * 1000;

  return (
    <>
      <Nav />
      <main className="min-h-screen bg-paper">
        <section className="border-b border-rule bg-paper-raised">
          <div className="mx-auto max-w-6xl px-5 py-10 sm:px-8 sm:py-14">
            <p className="font-mono text-xs uppercase tracking-[0.18em] text-accent">
              OPP-Track · India opportunity index
            </p>
            <div className="mt-3 flex flex-col justify-between gap-5 md:flex-row md:items-end">
              <div>
                <h1 className="font-display text-4xl font-bold tracking-tight text-ink sm:text-5xl">
                  Find your next opportunity.
                </h1>
                <p className="mt-3 max-w-2xl text-base leading-7 text-ink-muted">
                  Discover hackathons, internships, competitions, scholarships,
                  fellowships and certifications. Listings are paginated and
                  linked to their source pages.
                </p>
              </div>
              <div className="grid grid-cols-2 gap-2 sm:min-w-64">
                <div className="rounded-lg border border-rule bg-surface px-4 py-3">
                  <p className="font-mono text-[10px] uppercase tracking-wider text-ink-muted">Catalogue</p>
                  <p className="mt-1 font-display text-2xl font-semibold text-ink">
                    {manifest?.item_count?.toLocaleString("en-IN") ?? "—"}
                  </p>
                  <p className="text-xs text-ink-muted">published records</p>
                </div>
                <div className="rounded-lg border border-rule bg-surface px-4 py-3">
                  <p className="font-mono text-[10px] uppercase tracking-wider text-ink-muted">Results</p>
                  <p className="mt-1 font-display text-2xl font-semibold text-ink">
                    {catalog ? count.toLocaleString("en-IN") : "—"}
                  </p>
                  <p className="text-xs text-ink-muted">matching filters</p>
                </div>
              </div>
            </div>
            {manifest?.generated_at && (
              <div className="mt-5">
                <p className="text-xs text-ink-faint">
                  Catalogue snapshot: {formatDate(manifest.generated_at)}
                </p>
                {snapshotIsStale && (
                  <p role="status" className="mt-2 inline-flex rounded-md border border-warning/30 bg-warning-soft px-3 py-2 text-xs text-warning">
                    This catalogue snapshot is more than 7 days old. Confirm dates and registration status on the source page before acting.
                  </p>
                )}
              </div>
            )}
          </div>
        </section>

        <section className="mx-auto max-w-6xl px-5 py-8 sm:px-8">
          <form onSubmit={submitSearch} className="grid gap-3 rounded-xl border border-rule bg-surface p-4 md:grid-cols-[minmax(0,1fr)_180px_150px_180px_auto]">
            <label className="block">
              <span className="mb-1.5 block text-xs font-semibold uppercase tracking-wider text-ink-muted">Search opportunities</span>
              <input
                value={draftQuery}
                onChange={(event) => setDraftQuery(event.target.value)}
                placeholder="Search title, organiser, source or keyword"
                className="w-full rounded-md border border-rule-strong bg-paper-raised px-3 py-2.5 text-sm text-ink outline-none focus:border-accent"
              />
            </label>
            <label className="block">
              <span className="mb-1.5 block text-xs font-semibold uppercase tracking-wider text-ink-muted">Category</span>
              <select
                value={category}
                onChange={(event) => changeCategory(event.target.value as (typeof CATEGORIES)[number])}
                className="w-full rounded-md border border-rule-strong bg-paper-raised px-3 py-2.5 text-sm text-ink outline-none focus:border-accent"
              >
                {CATEGORIES.map((item) => <option key={item}>{item}</option>)}
              </select>
            </label>
            <label className="block">
              <span className="mb-1.5 block text-xs font-semibold uppercase tracking-wider text-ink-muted">Delivery</span>
              <select
                value={mode}
                onChange={(event) => { setMode(event.target.value as typeof mode); setPage(1); }}
                className="w-full rounded-md border border-rule-strong bg-paper-raised px-3 py-2.5 text-sm text-ink outline-none focus:border-accent"
              >
                <option value="all">All modes</option>
                <option value="online">Online</option>
                <option value="offline">In person</option>
                <option value="hybrid">Hybrid</option>
              </select>
            </label>
            <label className="block">
              <span className="mb-1.5 block text-xs font-semibold uppercase tracking-wider text-ink-muted">City</span>
              <input
                value={cityDraft}
                onChange={(event) => setCityDraft(event.target.value)}
                placeholder="e.g. Hyderabad"
                className="w-full rounded-md border border-rule-strong bg-paper-raised px-3 py-2.5 text-sm text-ink outline-none focus:border-accent"
              />
            </label>
            <div className="flex items-end">
              <button type="submit" className="w-full rounded-md bg-ink px-5 py-2.5 text-sm font-semibold text-paper hover:opacity-90 md:w-auto">
                Search
              </button>
            </div>
          </form>

          <div className="mt-6 flex flex-wrap items-center justify-between gap-2">
            <p className="text-sm text-ink-muted">
              {loading ? "Loading catalogue…" : `Showing ${catalog?.items.length ?? 0} of ${count.toLocaleString("en-IN")} matching records`}
            </p>
            <p className="text-xs text-ink-faint">Page size: 24 · Sorted by application deadline</p>
          </div>

          {error && (
            <div role="alert" className="mt-5 rounded-lg border border-critical/30 bg-critical-soft p-4 text-sm text-critical">
              {error}
            </div>
          )}

          {loading && !catalog && (
            <div className="mt-6 grid gap-4 md:grid-cols-2">
              {[0, 1, 2, 3].map((item) => (
                <div key={item} className="h-48 animate-pulse rounded-xl border border-rule bg-surface" />
              ))}
            </div>
          )}

          {!loading && catalog?.items.length === 0 && !error && (
            <div className="mt-8 rounded-xl border border-rule bg-surface px-6 py-14 text-center">
              <h2 className="font-display text-xl font-semibold text-ink">No matching opportunities</h2>
              <p className="mt-2 text-sm text-ink-muted">Try a broader search or select all categories.</p>
              <button
                onClick={() => { setDraftQuery(""); setQuery(""); setCategory("All categories"); setCityDraft(""); setCity(""); setMode("all"); setPage(1); }}
                className="mt-4 text-sm font-semibold text-accent underline underline-offset-4"
              >
                Clear filters
              </button>
            </div>
          )}

          <div className="mt-5 grid gap-4 md:grid-cols-2">
            {catalog?.items.map((item) => (
              <article key={item.id ?? item.fingerprint ?? item.link} className="flex min-h-52 flex-col rounded-xl border border-rule bg-surface p-5 transition-shadow hover:shadow-sm">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className={`rounded-full px-2.5 py-1 text-[11px] font-semibold ${categoryStyle(item.type)}`}>
                    {item.type}
                  </span>
                  <span className="text-xs text-ink-muted">
                    {item.deadline ? `Application deadline · ${formatDate(item.deadline)}` : "No deadline listed"}
                  </span>
                </div>
                <h2 className="mt-4 font-display text-lg font-semibold leading-snug text-ink">{item.title}</h2>
                <p className="mt-1 text-xs text-ink-muted">
                  {item.organizer || item.source}
                  {item.location ? ` · ${item.location}` : ""}
                </p>
                {item.eligibility && (
                  <p className="mt-3 line-clamp-2 text-sm leading-6 text-ink-soft">{item.eligibility}</p>
                )}
                {item.tags && item.tags.length > 0 && (
                  <div className="mt-3 flex flex-wrap gap-1.5">
                    {item.tags.slice(0, 4).map((tag) => (
                      <span key={tag} className="rounded bg-paper px-2 py-1 text-[10px] text-ink-muted">{tag}</span>
                    ))}
                  </div>
                )}
                <div className="mt-auto flex items-center justify-between gap-3 pt-5">
                  <span className="text-[11px] text-ink-faint">Source: {item.source}</span>
                  {item.link ? (
                    <a href={item.link} target="_blank" rel="noreferrer" className="rounded-md border border-rule-strong px-3 py-2 text-xs font-semibold text-ink hover:bg-paper-raised">
                      View source ↗
                    </a>
                  ) : (
                    <span className="text-xs text-ink-faint">Source link unavailable</span>
                  )}
                </div>
              </article>
            ))}
          </div>

          {catalog && totalPages > 1 && (
            <nav aria-label="Catalogue pages" className="mt-8 flex items-center justify-center gap-4">
              <button
                disabled={page <= 1 || loading}
                onClick={() => setPage((current) => Math.max(1, current - 1))}
                className="rounded-md border border-rule-strong px-4 py-2 text-sm text-ink disabled:opacity-40"
              >
                Previous
              </button>
              <span className="text-sm text-ink-muted">Page {page} of {totalPages}</span>
              <button
                disabled={page >= totalPages || loading}
                onClick={() => setPage((current) => Math.min(totalPages, current + 1))}
                className="rounded-md border border-rule-strong px-4 py-2 text-sm text-ink disabled:opacity-40"
              >
                Next
              </button>
            </nav>
          )}
        </section>
      </main>
    </>
  );
}
