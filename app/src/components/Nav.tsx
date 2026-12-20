import { navigate } from "../router";

/** Shared navigation for the public catalogue and admin status page. */
export default function Nav() {
  return (
    <header className="border-b border-rule bg-paper-raised">
      <div className="mx-auto flex max-w-5xl items-center justify-between px-6 py-4">
        <button
          onClick={() => navigate("/")}
          className="font-display text-lg font-semibold tracking-tight text-ink"
        >
          OppTrack
        </button>

        <nav className="flex items-center gap-5 text-sm">
          <button
            onClick={() => navigate("/")}
            className="text-ink-soft hover:text-ink"
          >
            Home
          </button>
          <button
            onClick={() => navigate("/events")}
            className="text-ink-soft hover:text-ink"
          >
            Opportunities
          </button>
          <button
            onClick={() => navigate("/login")}
            className="rounded-md border border-rule-strong px-3 py-1.5 text-ink-soft hover:bg-paper"
          >
            Admin
          </button>
        </nav>
      </div>
    </header>
  );
}
