/**
 * Browser-side navigation state only. Authentication is performed by the API;
 * the browser never contains the password verifier, session signing key, or
 * edit-write secret. The server session is an HttpOnly cookie.
 */

const SESSION_KEY = "opptrack.ui-session.v1";

export async function login(username: string, password: string): Promise<boolean> {
  try {
    const res = await fetch("/api/auth/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ username, password }),
    });
    if (!res.ok) return false;
    const body = (await res.json().catch(() => ({}))) as { authenticated?: boolean };
    if (body.authenticated !== true) return false;
    localStorage.setItem(SESSION_KEY, "1");
    return true;
  } catch {
    return false;
  }
}

export async function validateSession(): Promise<boolean> {
  try {
    const res = await fetch("/api/auth/session", { cache: "no-store" });
    const body = (await res.json().catch(() => ({}))) as { authenticated?: boolean };
    const valid = res.ok && body.authenticated === true;
    if (valid) localStorage.setItem(SESSION_KEY, "1");
    else localStorage.removeItem(SESSION_KEY);
    return valid;
  } catch {
    localStorage.removeItem(SESSION_KEY);
    return false;
  }
}

export async function logout(): Promise<void> {
  try {
    await fetch("/api/auth/logout", { method: "POST" });
  } finally {
    localStorage.removeItem(SESSION_KEY);
  }
}

/** This flag controls navigation only; the API independently verifies the cookie. */
export function isLoggedIn(): boolean {
  try {
    return localStorage.getItem(SESSION_KEY) === "1";
  } catch {
    return false;
  }
}
