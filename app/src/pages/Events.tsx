import { useEffect, useMemo, useState } from "react";
import Nav from "../components/Nav";
import { isLoggedIn, validateSession } from "../auth";
import { navigate } from "../router";
import {
  EDITABLE_FIELDS,
  FIELD_LABELS,
  applyEdits,
  loadCatalog,
  loadEdits,
  parsePrize,
  recordId,
  saveEdit,
  type EditableField,
  type LoadedCatalog,
  type Opportunity,
  type StoredEdit,
} from "../data";
import {
  formatDistance,
  hydrateCoords,
  isNonPhysical,
  resolveCoord,
  haversineKm,
  getLocationMode,
  getCost,
  isIndia,
  type Coord,
} from "../location";

/** Sort keys offered in the toolbar. */
type SortKey =
  | "deadline-asc"
  | "deadline-desc"
  | "prize-desc"
  | "prize-asc"
  | "added-desc"
  | "title-asc"
  | "source-asc"
  | "location-near"
  | "location-asc"
  | "region-bharat-first"
  | "cost-free-first";

const SORT_OPTIONS: { value: SortKey; label: string }[] = [
  { value: "deadline-asc", label: "Deadline · soonest" },
  { value: "deadline-desc", label: "Deadline · latest" },
  { value: "prize-desc", label: "Prize · highest" },
  { value: "prize-asc", label: "Prize · lowest" },
  { value: "location-near", label: "Location · nearest to me" },
  { value: "location-asc", label: "Location · A–Z" },
  { value: "added-desc", label: "Recently added" },
  { value: "title-asc", label: "Title · A–Z" },
  { value: "source-asc", label: "Source · A–Z" },
  { value: "region-bharat-first", label: "Region · Bharat first" },
  { value: "cost-free-first", label: "Cost · Free first" },
];

/**
 * Sort a copy of the visible items.
 *
 * Every key puts items with no value for that field last, whichever direction
 * is chosen — an empty deadline is not the "soonest" one, and an unpublished
 * prize is not the "lowest" one. Ties fall back to title so the order is
 * stable rather than dependent on the input sequence.
 *
 * `origin` is the viewer's coordinates, used only by `location-near`. When it
 * is null (geolocation unavailable or declined) the nearest-sort degrades to
 * "within India first, then A–Z", which is still a useful ordering rather than
 * a meaningless one.
 */
function sortItems(
  items: Opportunity[],
  key: SortKey,
  origin: Coord | null,
): Opportunity[] {
  const byTitle = (a: Opportunity, b: Opportunity) =>
    a.title.localeCompare(b.title, undefined, { sensitivity: "base" });

  const copy = [...items];
  copy.sort((a, b) => {
    switch (key) {
      case "deadline-asc":
      case "deadline-desc": {
        const av = a.deadline || "";
        const bv = b.deadline || "";
        if (!av && !bv) return byTitle(a, b);
        if (!av) return 1;
        if (!bv) return -1;
        const cmp = av.localeCompare(bv);
        return key === "deadline-asc" ? cmp || byTitle(a, b) : -cmp || byTitle(a, b);
      }
      case "prize-desc":
      case "prize-asc": {
        const ap = parsePrize(a.prize_pool);
        const bp = parsePrize(b.prize_pool);
        if (!ap && !bp) return byTitle(a, b);
        if (!ap) return 1;
        if (!bp) return -1;
        // Amounts are only comparable inside one currency.
        if (ap.currency !== bp.currency) return ap.currency.localeCompare(bp.currency);
        const cmp = ap.amount - bp.amount;
        return key === "prize-desc" ? -cmp || byTitle(a, b) : cmp || byTitle(a, b);
      }
      case "location-near": {
        const ac = resolveCoord(a.location);
        const bc = resolveCoord(b.location);
        // Unplaceable or online-located items sort last.
        if (!ac && !bc) return byTitle(a, b);
        if (!ac) return 1;
        if (!bc) return -1;
        if (origin) {
          const cmp = haversineKm(origin, ac) - haversineKm(origin, bc);
          return cmp || byTitle(a, b);
        }
        return byTitle(a, b);
      }
      case "location-asc": {
        const av = (a.location || "").trim();
        const bv = (b.location || "").trim();
        if (!av && !bv) return byTitle(a, b);
        if (!av) return 1;
        if (!bv) return -1;
        return (
          av.localeCompare(bv, undefined, { sensitivity: "base" }) || byTitle(a, b)
        );
      }
      case "added-desc": {
        const av = a.date_added || "";
        const bv = b.date_added || "";
        if (!av && !bv) return byTitle(a, b);
        if (!av) return 1;
        if (!bv) return -1;
        return -av.localeCompare(bv) || byTitle(a, b);
      }
      case "source-asc": {
        const cmp = a.source.localeCompare(b.source, undefined, {
          sensitivity: "base",
        });
        return cmp || byTitle(a, b);
      }
      case "region-bharat-first": {
        const ai = isIndia(a.location);
        const bi = isIndia(b.location);
        if (ai && !bi) return -1;
        if (!ai && bi) return 1;
        if (ai && bi) return byTitle(a, b);
        // non-India after; keep stable
        return byTitle(a, b);
      }
      case "cost-free-first": {
        const ac = getCost(a);
        const bc = getCost(b);
        const rank = (c: "free" | "paid" | "unknown") => (c === "free" ? 0 : c === "paid" ? 1 : 2);
        const rc = rank(ac) - rank(bc);
        if (rc !== 0) return rc;
        return byTitle(a, b);
      }
      case "title-asc":
      default:
        return byTitle(a, b);
    }
  });
  return copy;
}

/**
 * Inline edit form for one opportunity.
 *
 * Kept as a small controlled component so the parent list stays a simple map.
 * Saving goes through `saveEdit` → POST /api/edits (the shared store); the
 * parent merges the returned override so the row updates without a refetch.
 */
function EditRow({
  item,
  onSaved,
  onCancel,
}: {
  item: Opportunity;
  onSaved: (id: string, edit: StoredEdit) => void;
  onCancel: () => void;
}) {
  const id = recordId(item);
  const [draft, setDraft] = useState<Record<EditableField, string>>(() => {
    const initial = {} as Record<EditableField, string>;
    for (const field of EDITABLE_FIELDS) initial[field] = item[field] ?? "";
    return initial;
  });
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!id) {
      setError("This item has no stable id and cannot be edited.");
      return;
    }
    setSaving(true);
    setError(null);
    // Only send fields that actually changed.
    const changed: Partial<Record<EditableField, string>> = {};
    for (const field of EDITABLE_FIELDS) {
      if (draft[field] !== (item[field] ?? "")) changed[field] = draft[field];
    }
    if (Object.keys(changed).length === 0) {
      setSaving(false);
      onCancel();
      return;
    }
    const res = await saveEdit(id, changed);
    setSaving(false);
    if (!res.ok || !res.edit) {
      setError(res.error ?? "Save failed.");
      return;
    }
    onSaved(id, res.edit);
  };

  return (
    <form onSubmit={submit} className="mt-3 space-y-2 rounded-md border border-rule-strong bg-paper-raised p-3">
      <div className="grid gap-2 sm:grid-cols-2">
        {EDITABLE_FIELDS.map((field) => (
          <label key={field} className="flex flex-col gap-1">
            <span className="font-mono text-[10px] uppercase tracking-widest text-ink-muted">
              {FIELD_LABELS[field]}
            </span>
            <input
              value={draft[field]}
              onChange={(e) => setDraft((d) => ({ ...d, [field]: e.target.value }))}
              className="rounded-md border border-rule-strong bg-surface px-2 py-1.5 text-sm text-ink outline-none focus:border-accent"
            />
          </label>
        ))}
      </div>
      {error && <p className="text-sm text-critical">{error}</p>}
      <div className="flex gap-2">
        <button
          type="submit"
          disabled={saving}
          className="rounded-md border border-ink bg-ink px-3 py-1.5 text-sm text-paper disabled:opacity-50"
        >
          {saving ? "Saving…" : "Save"}
        </button>
        <button
          type="button"
          onClick={onCancel}
          className="rounded-md border border-rule-strong px-3 py-1.5 text-sm text-ink-soft hover:bg-paper-raised"
        >
          Cancel
        </button>
      </div>
    </form>
  );
}

const FILTERS_KEY = "opptrack:events:filters:v1";
const SORT_KEYS = new Set<string>([
  "deadline-asc",
  "deadline-desc",
  "added-desc",
  "added-asc",
  "title-asc",
  "source-asc",
  "location-near",
  "location-asc",
  "region-bharat-first",
  "cost-free-first",
]);
const MODE_VALUES = new Set(["all", "in-person", "online", "hybrid", "unknown"]);
const COST_VALUES = new Set(["all", "free", "paid", "unknown"]);
const REGION_VALUES = new Set(["all", "bharat", "outside", "unknown"]);
const DEADLINE_VALUES = new Set(["all", "has", "none"]);

/**
 * Restore filter state. Stored state supplies the defaults, while any query
 * string parameters override it, so shared links always win over stale
 * localStorage. Unknown values are normalised rather than trusted, otherwise a
 * hand-edited URL can put the <select> into a state with no matching option.
 */
function readInitialFilters() {
  let obj: Record<string, any> = {};
  try {
    const raw = localStorage.getItem(FILTERS_KEY);
    if (raw) {
      const parsed = JSON.parse(raw);
      if (parsed && typeof parsed === "object") obj = { ...parsed };
    }
  } catch {}
  try {
    const sp = new URLSearchParams(window.location.search);
    if (sp.has("q")) obj.query = sp.get("q") || "";
    if (sp.has("sort")) obj.sortKey = sp.get("sort");
    if (sp.has("type")) obj.typeFilter = sp.get("type");
    if (sp.has("mode")) obj.modeFilter = sp.get("mode");
    if (sp.has("cost")) obj.costFilter = sp.get("cost");
    if (sp.has("region")) obj.regionFilter = sp.get("region");
    if (sp.has("deadline")) obj.deadlineFilter = sp.get("deadline");
    if (sp.has("tags")) obj.tagFilter = (sp.get("tags") || "").split(",").filter(Boolean);
    if (sp.has("sources")) obj.sourceFilter = (sp.get("sources") || "").split(",").filter(Boolean);
  } catch {}

  if (!SORT_KEYS.has(obj.sortKey)) obj.sortKey = "deadline-asc";
  if (!MODE_VALUES.has(obj.modeFilter)) obj.modeFilter = "all";
  if (!COST_VALUES.has(obj.costFilter)) obj.costFilter = "all";
  if (!REGION_VALUES.has(obj.regionFilter)) obj.regionFilter = "all";
  if (!DEADLINE_VALUES.has(obj.deadlineFilter)) obj.deadlineFilter = "all";
  if (typeof obj.query !== "string") obj.query = "";
  if (typeof obj.typeFilter !== "string") obj.typeFilter = "All";
  if (!Array.isArray(obj.tagFilter)) obj.tagFilter = [];
  if (!Array.isArray(obj.sourceFilter)) obj.sourceFilter = [];
  obj.tagFilter = obj.tagFilter.filter((v: unknown) => typeof v === "string");
  obj.sourceFilter = obj.sourceFilter.filter((v: unknown) => typeof v === "string");
  return obj;
}

/** Gated events page — only rendered for a logged-in session. */
export default function Events() {
  const init = useMemo(() => readInitialFilters(), []);
  const [data, setData] = useState<LoadedCatalog | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [typeFilter, setTypeFilter] = useState<string>(init.typeFilter || "All");
  const [query, setQuery] = useState<string>(init.query || "");
  const [sortKey, setSortKey] = useState<SortKey>(init.sortKey || "deadline-asc");
  const [modeFilter, setModeFilter] = useState<string>(init.modeFilter || "all");
  const [costFilter, setCostFilter] = useState<string>(init.costFilter || "all");
  const [regionFilter, setRegionFilter] = useState<string>(init.regionFilter || "all");
  const [deadlineFilter, setDeadlineFilter] = useState<string>(init.deadlineFilter || "all");
  const [tagFilter, setTagFilter] = useState<string[]>(Array.isArray(init.tagFilter) ? init.tagFilter : []);
  const [sourceFilter, setSourceFilter] = useState<string[]>(Array.isArray(init.sourceFilter) ? init.sourceFilter : []);
  const [pageSize, setPageSize] = useState<number>(50);

  // Shared edits + whether the deployment can store them at all.
  const [edits, setEdits] = useState<Record<string, StoredEdit>>({});
  const [editsConfigured, setEditsConfigured] = useState(false);
  const [editingId, setEditingId] = useState<string | null>(null);

  // Viewer coordinates for the nearest-location sort.
  const [origin, setOrigin] = useState<Coord | null>(null);
  const [geoState, setGeoState] = useState<"idle" | "asking" | "denied" | "ready">("idle");

  // The UI flag is not a security boundary; validate the HttpOnly server session.
  useEffect(() => {
    let active = true;
    validateSession().then((valid) => {
      if (active && !valid) navigate("/login");
    });
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    let cancelled = false;
    loadCatalog()
      .then((res) => !cancelled && setData(res))
      .catch((err) => !cancelled && setError(String(err?.message ?? err)));
    loadEdits()
      .then((state) => {
        if (cancelled) return;
        setEdits(state.edits);
        setEditsConfigured(state.configured);
      })
      .catch(() => undefined);
    return () => {
      cancelled = true;
    };
  }, []);

  // Ask for the viewer's position only when the nearest-sort is chosen, so the
  // permission prompt is tied to a clear user action.
  useEffect(() => {
    if (sortKey !== "location-near" || origin || geoState === "asking") return;
    if (typeof navigator === "undefined" || !navigator.geolocation) {
      setGeoState("denied");
      return;
    }
    setGeoState("asking");
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        setOrigin({ lat: pos.coords.latitude, lon: pos.coords.longitude });
        setGeoState("ready");
      },
      () => setGeoState("denied"),
      { enableHighAccuracy: false, timeout: 10_000, maximumAge: 600_000 },
    );
  }, [sortKey, origin, geoState]);

  const types = useMemo(() => {
    if (!data) return [];
    const set = new Set<string>();
    for (const item of data.items) if (item.type) set.add(item.type);
    return ["All", ...Array.from(set).sort()];
  }, [data]);

  /** Catalog with stored edits merged in. */
  const merged = useMemo(
    () => (data ? applyEdits(data.items, edits) : []),
    [data, edits],
  );

  // Load the scrape-time geocoding results (public/data/locations.json). When
  // they arrive, `coordsVersion` changes and the list re-sorts with the real
  // coordinates instead of the gazetteer fallback.
  const [coordsVersion, setCoordsVersion] = useState(0);
  useEffect(() => {
    let cancelled = false;
    hydrateCoords().then((n) => {
      if (!cancelled && n > 0) setCoordsVersion(n);
    });
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    try {
      const obj = {
        query,
        sortKey,
        typeFilter,
        modeFilter,
        costFilter,
        regionFilter,
        deadlineFilter,
        tagFilter,
        sourceFilter,
      };
      localStorage.setItem(FILTERS_KEY, JSON.stringify(obj));
      const sp = new URLSearchParams();
      if (query) sp.set("q", query);
      if (sortKey) sp.set("sort", sortKey);
      if (typeFilter && typeFilter !== "All") sp.set("type", typeFilter);
      if (modeFilter && modeFilter !== "all") sp.set("mode", modeFilter);
      if (costFilter && costFilter !== "all") sp.set("cost", costFilter);
      if (regionFilter && regionFilter !== "all") sp.set("region", regionFilter);
      if (deadlineFilter && deadlineFilter !== "all") sp.set("deadline", deadlineFilter);
      if (tagFilter.length) sp.set("tags", tagFilter.join(","));
      if (sourceFilter.length) sp.set("sources", sourceFilter.join(","));
      const qs = sp.toString();
      const url = qs ? `${window.location.pathname}?${qs}` : window.location.pathname;
      history.replaceState(null, "", url);
    } catch {}
  }, [query, sortKey, typeFilter, modeFilter, costFilter, regionFilter, deadlineFilter, tagFilter, sourceFilter]);

  useEffect(() => {
    const onPop = () => {
      const sp = new URLSearchParams(window.location.search);
      setQuery(sp.get("q") || "");
      const sk = sp.get("sort") as SortKey | null;
      if (sk) setSortKey(sk);
      setTypeFilter(sp.get("type") || "All");
      setModeFilter(sp.get("mode") || "all");
      setCostFilter(sp.get("cost") || "all");
      setRegionFilter(sp.get("region") || "all");
      setDeadlineFilter(sp.get("deadline") || "all");
      setTagFilter((sp.get("tags") || "").split(",").filter(Boolean));
      setSourceFilter((sp.get("sources") || "").split(",").filter(Boolean));
    };
    window.addEventListener("popstate", onPop);
    return () => window.removeEventListener("popstate", onPop);
  }, []);

  const allTags = useMemo(() => {
    if (!data) return [] as string[];
    const counts = new Map<string, number>();
    for (const item of merged) {
      if (Array.isArray(item.tags)) {
        for (const t of item.tags) {
          if (!t) continue;
          const tag = String(t);
          counts.set(tag, (counts.get(tag) || 0) + 1);
        }
      }
    }
    // Most common tags first so the capped list stays useful on large catalogs.
    return Array.from(counts.entries())
      .sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]))
      .map(([tag]) => tag)
      .slice(0, 80);
  }, [data, merged]);

  const allSources = useMemo(() => {
    if (!data) return [] as string[];
    const set = new Set<string>();
    for (const item of merged) {
      if (item.source) set.add(item.source);
    }
    return Array.from(set).sort();
  }, [data, merged]);

  const visibleAll = useMemo(() => {
    const q = query.trim().toLowerCase();
    const filtered = merged.filter((item) => {
      if (typeFilter !== "All" && item.type !== typeFilter) return false;
      const mode = getLocationMode(item.location);
      if (modeFilter !== "all" && mode !== modeFilter) return false;
      const cost = getCost(item);
      if (costFilter !== "all" && cost !== costFilter) return false;
      const loc = (item.location || "").trim();
      const inBharat = isIndia(item.location);
      if (regionFilter === "bharat" && !inBharat) return false;
      // "Outside Bharat" means a known physical place that is not in India.
      // Online/unknown locations have no geography, so they belong in the
      // "No region data" bucket instead of being claimed as foreign.
      if (
        regionFilter === "outside" &&
        (inBharat || !loc || mode === "online" || mode === "unknown")
      ) {
        return false;
      }
      if (
        regionFilter === "unknown" &&
        (inBharat || (loc && mode !== "online" && mode !== "unknown"))
      ) {
        return false;
      }
      if (deadlineFilter === "has" && !item.deadline) return false;
      if (deadlineFilter === "none" && item.deadline) return false;
      if (tagFilter.length) {
        const tags = Array.isArray(item.tags) ? item.tags.map((t) => String(t)) : [];
        const hasTag = tagFilter.some((tf) => tags.includes(tf));
        if (!hasTag) return false;
      }
      if (sourceFilter.length) {
        if (!sourceFilter.includes(item.source)) return false;
      }
      if (!q) return true;
      const haystack = [
        item.title,
        item.source,
        item.organizer,
        item.notes,
        Array.isArray(item.tags) ? item.tags.join(" ") : "",
        item.location,
        item.type,
      ]
        .filter(Boolean)
        .join(" ")
        .toLowerCase();
      return haystack.includes(q);
    });
    return sortItems(filtered, sortKey, origin);
    // coordsVersion is deliberately a dependency: it is not read in the body,
    // but it signals that `resolveCoord` now returns better values.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [merged, typeFilter, query, sortKey, origin, coordsVersion, modeFilter, costFilter, regionFilter, deadlineFilter, tagFilter, sourceFilter]);

  const visible = useMemo(() => visibleAll.slice(0, pageSize), [visibleAll, pageSize]);

  const onSaved = (id: string, edit: StoredEdit) =>
    setEdits((prev) => ({ ...prev, [id]: edit }));

  if (!isLoggedIn()) {
    return (
      <>
        <Nav />
        <main className="mx-auto max-w-5xl px-6 py-20 text-ink-muted">
          Redirecting to login…
        </main>
      </>
    );
  }

  return (
    <>
      <Nav />
      <main className="mx-auto max-w-5xl px-6 py-10">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <p className="font-mono text-xs uppercase tracking-widest text-ink-muted">
              Members only
            </p>
            <h1 className="mt-2 font-display text-3xl font-bold tracking-tight text-ink">
              Events
            </h1>
          </div>
          {data && (
            <p className="text-sm text-ink-muted" aria-live="polite">
              {visibleAll.length.toLocaleString()} of{" "}
              {merged.length.toLocaleString()} items
              {data.manifest && (
                <> · updated {data.manifest.generated_at.slice(0, 10)}</>
              )}
            </p>
          )}
        </div>

        <div className="mt-6 flex flex-wrap items-center gap-3">
          <input
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search title, source, tags, organizer, notes…"
            className="w-64 rounded-md border border-rule-strong bg-surface px-3 py-2 text-sm text-ink outline-none focus:border-accent"
          />
          <label className="flex items-center gap-2 text-sm text-ink-muted">
            <span className="font-mono text-xs uppercase tracking-widest">
              Sort
            </span>
            <select
              value={sortKey}
              onChange={(e) => setSortKey(e.target.value as SortKey)}
              className="rounded-md border border-rule-strong bg-surface px-3 py-2 text-sm text-ink outline-none focus:border-accent"
            >
              {SORT_OPTIONS.map((opt) => (
                <option key={opt.value} value={opt.value}>
                  {opt.label}
                </option>
              ))}
            </select>
          </label>
          <div className="flex flex-wrap gap-2">
            {types.map((t) => (
              <button
                key={t}
                onClick={() => setTypeFilter(t)}
                className={
                  "rounded-full border px-3 py-1 text-sm " +
                  (t === typeFilter
                    ? "border-ink bg-ink text-paper"
                    : "border-rule-strong text-ink-soft hover:bg-paper-raised")
                }
              >
                {t}
              </button>
            ))}
          </div>
        </div>

        <section className="mt-4 rounded-md border border-rule-strong bg-surface p-3" role="group" aria-label="Classification filters">
          <div className="flex items-center justify-between">
            <p className="font-display text-sm font-semibold tracking-tight text-ink">Classify & Sort</p>
            <button
              type="button"
              onClick={() => {
                setModeFilter("all");
                setCostFilter("all");
                setRegionFilter("all");
                setDeadlineFilter("all");
                setTagFilter([]);
                setSourceFilter([]);
                setTypeFilter("All");
                setQuery("");
              }}
              className="rounded-md border border-rule-strong px-2 py-1 text-xs text-ink-soft hover:bg-paper-raised"
            >
              Clear all
            </button>
          </div>
          <div className="mt-2 flex flex-wrap items-center gap-2 text-sm">
            <label className="flex items-center gap-2 text-ink-muted">
              <span className="font-mono text-[10px] uppercase tracking-widest">Mode</span>
              <select
                value={modeFilter}
                onChange={(e) => setModeFilter(e.target.value)}
                className="rounded-md border border-rule-strong bg-surface px-2 py-1 text-sm text-ink"
              >
                <option value="all">All</option>
                <option value="in-person">In-person</option>
                <option value="online">Online</option>
                <option value="hybrid">Hybrid</option>
                <option value="unknown">Unknown</option>
              </select>
            </label>
            <label className="flex items-center gap-2 text-ink-muted">
              <span className="font-mono text-[10px] uppercase tracking-widest">Cost</span>
              <select
                value={costFilter}
                onChange={(e) => setCostFilter(e.target.value)}
                className="rounded-md border border-rule-strong bg-surface px-2 py-1 text-sm text-ink"
              >
                <option value="all">All</option>
                <option value="free">Free</option>
                <option value="paid">Paid</option>
                <option value="unknown">Unknown</option>
              </select>
            </label>
            <label className="flex items-center gap-2 text-ink-muted">
              <span className="font-mono text-[10px] uppercase tracking-widest">Region</span>
              <select
                value={regionFilter}
                onChange={(e) => setRegionFilter(e.target.value)}
                className="rounded-md border border-rule-strong bg-surface px-2 py-1 text-sm text-ink"
              >
                <option value="all">All</option>
                <option value="bharat">Bharat (India)</option>
                <option value="outside">Outside Bharat</option>
                <option value="unknown">No region data</option>
              </select>
            </label>
            <label className="flex items-center gap-2 text-ink-muted">
              <span className="font-mono text-[10px] uppercase tracking-widest">Deadline</span>
              <select
                value={deadlineFilter}
                onChange={(e) => setDeadlineFilter(e.target.value)}
                className="rounded-md border border-rule-strong bg-surface px-2 py-1 text-sm text-ink"
              >
                <option value="all">All</option>
                <option value="has">Has deadline</option>
                <option value="none">No deadline</option>
              </select>
            </label>
            {allSources.length > 0 && (
              <details className="rounded-md border border-rule-strong px-2 py-1">
                <summary className="cursor-pointer text-xs text-ink-soft">Source</summary>
                <div className="mt-1 flex max-h-40 flex-wrap gap-1 overflow-auto">
                  {allSources.map((s) => (
                    <button
                      key={s}
                      type="button"
                      aria-pressed={sourceFilter.includes(s)}
                      onClick={() => {
                        setSourceFilter((prev) =>
                          prev.includes(s) ? prev.filter((x) => x !== s) : [...prev, s],
                        );
                      }}
                      className={
                        "rounded-full border px-2 py-0.5 text-xs " +
                        (sourceFilter.includes(s)
                          ? "border-ink bg-ink text-paper"
                          : "border-rule-strong text-ink-soft hover:bg-paper-raised")
                      }
                    >
                      {s}
                    </button>
                  ))}
                </div>
              </details>
            )}
            {allTags.length > 0 && (
              <details className="rounded-md border border-rule-strong px-2 py-1">
                <summary className="cursor-pointer text-xs text-ink-soft">Tags</summary>
                <div className="mt-1 flex max-h-40 flex-wrap gap-1 overflow-auto">
                  {allTags.slice(0, 80).map((t) => (
                    <button
                      key={t}
                      type="button"
                      aria-pressed={tagFilter.includes(t)}
                      onClick={() => {
                        setTagFilter((prev) =>
                          prev.includes(t) ? prev.filter((x) => x !== t) : [...prev, t],
                        );
                      }}
                      className={
                        "rounded-full border px-2 py-0.5 text-xs " +
                        (tagFilter.includes(t)
                          ? "border-ink bg-ink text-paper"
                          : "border-rule-strong text-ink-soft hover:bg-paper-raised")
                      }
                    >
                      {t}
                    </button>
                  ))}
                </div>
              </details>
            )}
          </div>
          {(modeFilter !== "all" ||
            costFilter !== "all" ||
            regionFilter !== "all" ||
            deadlineFilter !== "all" ||
            tagFilter.length > 0 ||
            sourceFilter.length > 0 ||
            typeFilter !== "All") && (
            <div className="mt-2 flex flex-wrap gap-1" aria-live="polite">
              {modeFilter !== "all" && (
                <span className="rounded-full border border-rule-strong px-2 py-0.5 text-xs text-ink-soft">
                  Mode: {modeFilter}
                </span>
              )}
              {costFilter !== "all" && (
                <span className="rounded-full border border-rule-strong px-2 py-0.5 text-xs text-ink-soft">
                  Cost: {costFilter}
                </span>
              )}
              {regionFilter !== "all" && (
                <span className="rounded-full border border-rule-strong px-2 py-0.5 text-xs text-ink-soft">
                  Region: {regionFilter}
                </span>
              )}
              {deadlineFilter !== "all" && (
                <span className="rounded-full border border-rule-strong px-2 py-0.5 text-xs text-ink-soft">
                  Deadline: {deadlineFilter}
                </span>
              )}
              {typeFilter !== "All" && (
                <span className="rounded-full border border-rule-strong px-2 py-0.5 text-xs text-ink-soft">
                  Type: {typeFilter}
                </span>
              )}
              {tagFilter.map((t) => (
                <button
                  key={`tag-${t}`}
                  type="button"
                  onClick={() => setTagFilter((prev) => prev.filter((x) => x !== t))}
                  className="rounded-full border border-rule-strong px-2 py-0.5 text-xs text-ink-soft hover:bg-paper-raised"
                >
                  Tag: {t} ×
                </button>
              ))}
              {sourceFilter.map((s) => (
                <button
                  key={`src-${s}`}
                  type="button"
                  onClick={() => setSourceFilter((prev) => prev.filter((x) => x !== s))}
                  className="rounded-full border border-rule-strong px-2 py-0.5 text-xs text-ink-soft hover:bg-paper-raised"
                >
                  Source: {s} ×
                </button>
              ))}
            </div>
          )}
        </section>

        {sortKey === "location-near" && (
          <p className="mt-3 text-sm text-ink-muted">
            {geoState === "ready" && origin
              ? "Sorted by distance from your current location."
              : geoState === "denied"
                ? "Location unavailable — showing placeable locations first, then A–Z."
                : "Requesting your location…"}
          </p>
        )}

        {error && (
          <p className="mt-8 rounded-md bg-critical-soft px-4 py-3 text-sm text-critical">
            {error}
          </p>
        )}

        {!data && !error && (
          <p className="mt-10 text-ink-muted">Loading catalog…</p>
        )}

        {data && (
          <ul className="mt-8 divide-y divide-rule border-y border-rule">
            {visible.map((item) => {
              const id = recordId(item);
              const dist =
                sortKey === "location-near" && origin
                  ? (() => {
                      const c = resolveCoord(item.location);
                      return c ? haversineKm(origin, c) : null;
                    })()
                  : null;
              return (
                <li key={recordId(item) || item.link || `${item.source}:${item.title}`} className="py-4">
                  <div className="flex items-start justify-between gap-4">
                    <div>
                      <a
                        href={item.link}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="font-medium text-ink hover:text-accent"
                      >
                        {item.title}
                      </a>
                      {item.edited && (
                        <span className="ml-2 rounded-full bg-safe-soft px-2 py-0.5 font-mono text-[10px] uppercase tracking-widest text-safe">
                          edited
                        </span>
                      )}
                      <p className="mt-1 text-sm text-ink-muted">
                        {item.source}
                        {item.eligibility && <> · {item.eligibility}</>}
                        {item.location && (
                          <>
                            {" · "}
                            {item.location}
                            {isNonPhysical(item.location) ? null : dist !== null ? (
                              <span className="text-ink-soft"> ({formatDistance(dist)})</span>
                            ) : null}
                          </>
                        )}
                      </p>
                      {item.prize_pool && (
                        <p className="mt-1 font-mono text-xs text-safe">
                          {item.prize_pool}
                        </p>
                      )}
                    </div>
                    <div className="shrink-0 text-right">
                      <span className="rounded-md bg-paper-raised px-2 py-1 font-mono text-xs text-ink-soft">
                        {item.type}
                      </span>
                      {item.deadline && (
                        <p className="mt-1.5 font-mono text-xs text-ink-muted">
                          {item.deadline}
                        </p>
                      )}
                      <button
                        type="button"
                        onClick={() => setEditingId(editingId === id ? null : id)}
                        disabled={!id || !editsConfigured}
                        title={
                          !editsConfigured
                            ? "Editing is not configured on this deployment"
                            : !id
                              ? "This item has no stable id"
                              : "Edit this opportunity"
                        }
                        className="mt-2 block rounded-md border border-rule-strong px-2 py-1 font-mono text-xs text-ink-soft hover:bg-paper-raised disabled:cursor-not-allowed disabled:opacity-40"
                      >
                        {editingId === id ? "Close" : "Edit"}
                      </button>
                    </div>
                  </div>
                  {editingId === id && (
                    <EditRow
                      item={item}
                      onSaved={(savedId, edit) => {
                        onSaved(savedId, edit);
                        setEditingId(null);
                      }}
                      onCancel={() => setEditingId(null)}
                    />
                  )}
                </li>
              );
            })}
            {visibleAll.length === 0 && (
              <li className="py-10 text-center text-ink-muted">
                No items match this filter.
              </li>
            )}
          </ul>
        )}
        {data && visibleAll.length > visible.length && (
          <div className="mt-4 flex justify-center">
            <button
              type="button"
              onClick={() => setPageSize((p) => p + 50)}
              className="rounded-md border border-rule-strong px-3 py-1.5 text-sm text-ink-soft hover:bg-paper-raised"
            >
              Load more
            </button>
          </div>
        )}
      </main>
    </>
  );
}
