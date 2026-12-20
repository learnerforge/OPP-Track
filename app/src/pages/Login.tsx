import Nav from "../components/Nav";

/** Admin route placeholder until server-side authentication is implemented. */
export default function Login() {
  return (
    <>
      <Nav />
      <main className="mx-auto max-w-2xl px-6 py-20">
        <p className="font-mono text-xs uppercase tracking-widest text-ink-muted">
          Administration
        </p>
        <h1 className="mt-3 font-display text-3xl font-bold tracking-tight text-ink">
          Admin access is temporarily disabled
        </h1>
        <p className="mt-4 max-w-xl text-sm leading-relaxed text-ink-soft">
          The public opportunity catalogue remains available. Administrative
          editing will be restored after server-side authentication and
          authorization are implemented. No password or shared token is
          accepted by this page.
        </p>
      </main>
    </>
  );
}
