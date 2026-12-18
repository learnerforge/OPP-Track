import { createHmac, scryptSync, timingSafeEqual } from 'node:crypto';
import type { ApiRequest } from './types.js';

const COOKIE_NAME = 'opptrack_session';
const SESSION_TTL_SECONDS = 60 * 60 * 24 * 7;
const HASH_RE = /^[a-f0-9]{128}$/i;
const SALT_RE = /^(?:[a-f0-9]{2}){16,}$/i;

function constantTimeTextEqual(a: string, b: string): boolean {
  const left = Buffer.from(a, 'utf8');
  const right = Buffer.from(b, 'utf8');
  return left.length === right.length && timingSafeEqual(left, right);
}

export function authConfigured(): boolean {
  return Boolean(
    process.env.OPP_TRACK_USERNAME?.trim() &&
    process.env.OPP_TRACK_PASSWORD_HASH &&
    HASH_RE.test(process.env.OPP_TRACK_PASSWORD_HASH) &&
    process.env.OPP_TRACK_PASSWORD_SALT &&
    SALT_RE.test(process.env.OPP_TRACK_PASSWORD_SALT) &&
    process.env.OPP_TRACK_SESSION_SECRET &&
    process.env.OPP_TRACK_SESSION_SECRET.length >= 32,
  );
}

export function verifyCredentials(username: string, password: string): boolean {
  if (!authConfigured()) return false;
  const expectedUsername = process.env.OPP_TRACK_USERNAME!.trim();
  const usernameOk = constantTimeTextEqual(username.trim().toLowerCase(), expectedUsername.toLowerCase());
  const salt = Buffer.from(process.env.OPP_TRACK_PASSWORD_SALT!, 'hex');
  const expected = Buffer.from(process.env.OPP_TRACK_PASSWORD_HASH!, 'hex');
  const actual = scryptSync(password, salt, 64);
  const passwordOk = expected.length === actual.length && timingSafeEqual(actual, expected);
  return usernameOk && passwordOk;
}

function signExpiry(expiry: number): string {
  const secret = process.env.OPP_TRACK_SESSION_SECRET;
  if (!secret || secret.length < 32) throw new Error('Session signing is not configured.');
  return createHmac('sha256', secret).update(`opptrack-session:v1:${expiry}`).digest('hex');
}

export function createSessionCookie(now = Date.now()): string {
  if (!authConfigured()) throw new Error('Authentication is not configured.');
  const expiry = Math.floor(now / 1000) + SESSION_TTL_SECONDS;
  const value = `${expiry}.${signExpiry(expiry)}`;
  return `${COOKIE_NAME}=${value}; Path=/; HttpOnly; Secure; SameSite=Lax; Max-Age=${SESSION_TTL_SECONDS}`;
}

export function clearSessionCookie(): string {
  return `${COOKIE_NAME}=; Path=/; HttpOnly; Secure; SameSite=Lax; Max-Age=0`;
}

function headerValue(req: ApiRequest, name: string): string {
  const raw = req.headers?.[name.toLowerCase()] ?? req.headers?.[name];
  return (Array.isArray(raw) ? raw[0] : raw) ?? '';
}

/** Reject cross-origin state-changing requests in addition to SameSite cookies. */
export function isSameOrigin(req: ApiRequest): boolean {
  const origin = headerValue(req, 'origin');
  const host = headerValue(req, 'x-forwarded-host') || headerValue(req, 'host');
  if (!origin || !host) return false;
  try {
    const parsed = new URL(origin);
    const forwardedProto = headerValue(req, 'x-forwarded-proto').split(',')[0].trim().toLowerCase();
    const hostMatches = parsed.host.toLowerCase() === host.split(',')[0].trim().toLowerCase();
    const protocolMatches = !forwardedProto || parsed.protocol === `${forwardedProto}:`;
    return hostMatches && protocolMatches;
  } catch {
    return false;
  }
}

function readCookie(req: ApiRequest): string {
  const raw = req.headers?.cookie ?? req.headers?.Cookie;
  const header = Array.isArray(raw) ? raw[0] : raw;
  if (typeof header !== 'string') return '';
  for (const part of header.split(';')) {
    const trimmed = part.trim();
    if (trimmed.startsWith(`${COOKIE_NAME}=`)) return trimmed.slice(COOKIE_NAME.length + 1);
  }
  return '';
}

export function isAuthenticated(req: ApiRequest, now = Date.now()): boolean {
  if (!authConfigured()) return false;
  const value = readCookie(req);
  const separator = value.indexOf('.');
  if (separator < 1) return false;
  const expiry = Number(value.slice(0, separator));
  const signature = value.slice(separator + 1);
  const nowSeconds = Math.floor(now / 1000);
  if (!Number.isSafeInteger(expiry) || expiry <= nowSeconds || !/^[a-f0-9]{64}$/i.test(signature)) {
    return false;
  }
  const expected = Buffer.from(signExpiry(expiry), 'hex');
  const supplied = Buffer.from(signature, 'hex');
  return supplied.length === expected.length && timingSafeEqual(supplied, expected);
}
