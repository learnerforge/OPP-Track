import Nav from "../components/Nav";
import { navigate } from "../router";
import { isLoggedIn } from "../auth";

/** Public landing page — discovery is available without signing in. */
export default function Index() {
  const authed = isLoggedIn();

  return (
    <>
      <Nav />
      <main className="mx-auto max-w-6xl px-5 py-16 sm:px-8 sm:py-20">
        <p className="font-mono text-xs uppercase tracking-widest text-accent">
          India opportunity index
        </p>
        <h1 className="mt-3 max-w-4xl font-display text-4xl font-bold tracking-tight text-ink sm:text-6xl">
          Find opportunities worth your time.
        </h1>
        <p className="mt-5 max-w-2xl text-lg leading-relaxed text-ink-soft">
          Discover hackathons, internships, competitions, scholarships,
          fellowships, certifications and technology events. Browse verified
          source links, filter the catalogue and track what matters.
        </p>

        <div className="mt-8 flex flex-wrap gap-3">
          <button
            onClick={() => navigate("/events")}
            className="rounded-md bg-ink px-5 py-2.5 font-medium text-paper hover:opacity-90"
          >
            Explore opportunities
          </button>
          {authed ? (
            <button
              onClick={() => navigate("/manage")}
              className="rounded-md border border-rule-strong px-5 py-2.5 font-medium text-ink-soft hover:bg-paper-raised"
            >
              Manage catalogue
            </button>
          ) : (
            <button
              onClick={() => navigate("/login")}
              className="rounded-md border border-rule-strong px-5 py-2.5 font-medium text-ink-soft hover:bg-paper-raised"
            >
              Admin login
            </button>
          )}
          <a
            href="/api/health"
            className="rounded-md border border-rule-strong px-5 py-2.5 font-medium text-ink-soft hover:bg-paper-raised"
          >
            Pipeline health
          </a>
        </div>

        <dl className="mt-16 grid gap-4 sm:grid-cols-3">
          {[
            ["Source-linked catalogue", "Listings keep their original organiser or source URL; missing facts are not invented."],
            ["Structured classification", "Category, event format, topic, delivery mode and cost are separate data dimensions."],
            ["Quality-gated publishing", "Candidate data must pass validation and integrity checks before publication."],
          ].map(([title, body]) => (
            <div key={title} className="rounded-lg border border-rule bg-surface p-5">
              <dt className="font-display font-semibold text-ink">{title}</dt>
              <dd className="mt-2 text-sm leading-relaxed text-ink-muted">{body}</dd>
            </div>
          ))}
        </dl>
      </main>
    </>
  );
}
