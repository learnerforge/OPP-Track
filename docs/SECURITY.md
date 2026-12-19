# Security and deployment configuration

**Status:** Required before deploying the server-side authentication and private edit-store changes.

## 1. Security boundary

The opportunity catalogue and its static JSON snapshots are public. User edit records are private. The browser must never receive a password verifier, session signing key, Blob token, or edit-write secret.

The deployed app uses:
- Server-side username/password verification with Node's scrypt KDF.
- A signed seven-day session cookie with `HttpOnly`, `Secure`, and `SameSite=Lax`.
- Same-origin checks on login, logout, and edit writes.
- Authenticated `GET /api/edits` and `POST /api/edits`.
- Private Vercel Blob access for the edit document.
- Public opportunity API routes that do not merge private edits into responses.

The browser's localStorage flag only controls navigation. It is not accepted by the API as proof of identity.

## 2. Required Vercel environment variables

Set these in Vercel Project Settings → Environment Variables. Do not prefix them with `VITE_`.

| Variable | Value |
|---|---|
| `OPP_TRACK_USERNAME` | The single administrator username |
| `OPP_TRACK_PASSWORD_SALT` | Random salt, at least 16 bytes, hex encoded |
| `OPP_TRACK_PASSWORD_HASH` | 64-byte scrypt hash, hex encoded (128 hex characters) |
| `OPP_TRACK_SESSION_SECRET` | Random secret, at least 32 bytes (64 hex characters recommended) |
| `BLOB_STORE_ID` | Private Blob store ID, when using Vercel OIDC |
| `VERCEL_OIDC_TOKEN` | Vercel-managed short-lived token; connect the private store to the project |
| `BLOB_READ_WRITE_TOKEN` | Alternative server-only credential for non-Vercel environments; never expose it to the browser |

The application fails closed when authentication configuration is missing or malformed. A login attempt returns `503 auth_not_configured`; edit reads and writes remain unavailable.

### Generate the password verifier and session secret

Generate a fresh salt and session secret using a cryptographically secure random generator. Derive the password hash using Node's `scryptSync(password, salt, 64)`. Store the resulting salt, hash, and secret in Vercel environment variables. Never commit the plaintext password, salt, hash, or session secret.

Use a strong, unique administrator password and rotate it if it has ever been shared, embedded in a client bundle, or used as a demo credential.

## 3. Private Blob migration — mandatory

The edit document was previously written to a **public** Blob store. Vercel does not let an SDK call convert a public store into a private store by changing the `access` option; the store's access mode determines visibility. Create a new private store.

1. Before deploying this branch, securely export the existing `edits/catalog-edits.json` from the old public store.
2. Create a new Vercel Blob store with access set to **Private**.
3. Connect that private store to this Vercel project and the required deployment environments. Prefer Vercel OIDC; use a server-only read-write token only when necessary.
4. Import the existing edit JSON into the new private store at the exact pathname `edits/catalog-edits.json`.
5. Verify that the new deployment can read the document through the authenticated app and can save a harmless test edit.
6. Delete the old public edit blob (or old public store if dedicated to this data) and revoke its old read-write token. Confirm that the old public URL no longer serves the document.

**Do not deploy the new private-store code against the old public store.** The SDK access mode must match the store mode, and a public store cannot be made private by passing `access: 'private'`.

## 4. Login and edit routes

| Route | Access | Purpose |
|---|---|---|
| `POST /api/auth/login` | Public, same-origin only | Verify credentials and issue the session cookie |
| `GET /api/auth/session` | Cookie | Check current session |
| `POST /api/auth/logout` | Same-origin | Clear the session cookie |
| `GET /api/edits` | Valid session | Read the private edit overlay |
| `POST /api/edits` | Valid session + same-origin | Save an allow-listed edit |

Public `/api/opportunities` routes return catalogue data only. They do not return private edit fields or notes.

## 5. Additional production controls

- Configure Vercel Firewall rate limiting for `POST /api/auth/login`; application code does not yet provide a distributed rate limiter.
- Restrict production environment variables to Production and only the Preview environments that require admin access.
- Do not use the same password or signing key across projects.
- Rotate the session secret to invalidate all existing sessions.
- Review Blob store access mode and old public URLs during deployment.
- Keep dependency audit findings visible and resolve critical/high advisories before public production use.
- Treat the public catalogue as public information; never put personal notes or private eligibility documents into scraped record fields.

## 6. Verification checklist

- [ ] Auth environment variables are set in Vercel.
- [ ] Private Blob store is connected and contains the migrated edit document.
- [ ] Old public edit blob is deleted and old token revoked.
- [ ] Browser build contains no `VITE_EDITS_TOKEN`, password digest, or session secret.
- [ ] Unauthenticated `GET /api/edits` returns 401.
- [ ] Unauthenticated `POST /api/edits` returns 401.
- [ ] Cross-origin edit writes are rejected.
- [ ] Valid login sets an HttpOnly, Secure, SameSite=Lax cookie.
- [ ] Valid session can read and update an edit.
- [ ] Public opportunity API responses contain no user-edit overlay.
- [ ] Login rate limiting is enabled at the deployment edge.

## References

- [Vercel Private Storage](https://vercel.com/docs/vercel-blob/private-storage)
- [Vercel Blob SDK reference](https://vercel.com/docs/vercel-blob/using-blob-sdk)
- [Private Blob general availability announcement](https://vercel.com/changelog/vercel-private-blob-is-now-generally-available)
