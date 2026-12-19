import { isLoggedIn, logout } from "../auth";
import { navigate } from "../router";

/** Shared navigation for public discovery and the private management area. */
export default function Nav() {
  const authed = isLoggedIn();

  return (
    <header className="border-b border-rule bg-paper-raised">
      <div className="mx-auto flex max-w-6xl items-center justify-between px-5 py-4 sm:px-8">
        <button
          onClick={() => navigate("/")}
          className="font-display text-lg font-semibold tracking-tight text-ink"
        >
          OPP-Track
        </button>

        <nav aria-label="Main navigation" className="flex items-center gap-4 text-sm">
          <button onClick={() => navigate("/")} className="text-ink-soft hover:text-ink">
            Home
          </button>
          <button onClick={() => navigate("/events")} className="text-ink-soft hover:text-ink">
            Discover
          </button>
          {authed ? (
            <>
              <button onClick={() => navigate("/manage")} className="text-ink-soft hover:text-ink">
                Manage
              </button>
              <button
                onClick={() => {
                  void logout().finally(() => navigate("/"));
                }}
                className="rounded-md border border-rule-strong px-3 py-1.5 text-ink-soft hover:bg-paper"
              >
                Log out
              </button>
            </>
          ) : (
            <button
              onClick={() => navigate("/login")}
              className="rounded-md bg-ink px-3 py-1.5 text-paper hover:opacity-90"
            >
              Admin login
            </button>
          )}
        </nav>
      </div>
    </header>
  );
}
