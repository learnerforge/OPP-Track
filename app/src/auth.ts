/**
 * Admin authentication is intentionally unavailable in this public build.
 *
 * The previous browser-only credential check was not real authentication and
 * must not be used to protect administrative writes. Implement server-side
 * sessions before restoring login or edit permissions.
 */

export async function login(_username: string, _password: string): Promise<boolean> {
  return false;
}

export function logout(): void {
  // No client-side session is issued.
}

export function isLoggedIn(): boolean {
  return false;
}
