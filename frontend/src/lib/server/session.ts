import "server-only";

import { NextResponse, type NextRequest } from "next/server";

import type { ApiErrorBody } from "@/lib/types";

import { ACCESS_COOKIE, REFRESH_COOKIE } from "../auth-cookies";

const API_URL = process.env.API_URL ?? "http://localhost:8000";
const REFRESH_TOKEN_MAX_AGE = 7 * 24 * 60 * 60;

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  expires_in: number;
}

const baseCookie = {
  httpOnly: true, // not readable from JavaScript, so XSS cannot steal tokens
  secure: process.env.NODE_ENV === "production",
  sameSite: "lax" as const, // not sent on cross-site POSTs (CSRF protection)
};

export function errorResponse(status: number, code: string, message: string): NextResponse {
  const body: ApiErrorBody = { error: { code, message, details: null } };
  return NextResponse.json(body, { status });
}

/**
 * Call the FastAPI backend (server-side only). `path` is relative to /api/v1.
 * A network failure becomes a 503 in the standard error shape, so callers handle
 * every failure the same way.
 */
export async function backendFetch(path: string, init: RequestInit = {}): Promise<Response> {
  try {
    return await fetch(`${API_URL}/api/v1/${path}`, { ...init, cache: "no-store" });
  } catch {
    return errorResponse(
      503,
      "BACKEND_UNAVAILABLE",
      "We couldn't reach the server. Please try again in a moment.",
    );
  }
}

/** Headers for a JSON call, forwarding the browser's IP for login rate limiting. */
export function jsonHeaders(request: NextRequest): Headers {
  const headers = new Headers({ "content-type": "application/json" });
  const forwardedFor = request.headers.get("x-forwarded-for");
  if (forwardedFor) headers.set("x-forwarded-for", forwardedFor);
  return headers;
}

/** Re-emit a backend response (status + JSON body) to the browser unchanged. */
export async function relay(backendResponse: Response): Promise<NextResponse> {
  if (backendResponse.status === 204) {
    return new NextResponse(null, { status: 204 });
  }
  const body = await backendResponse.json().catch(() => null);
  const headers = new Headers();
  const retryAfter = backendResponse.headers.get("retry-after");
  if (retryAfter) headers.set("retry-after", retryAfter);
  return NextResponse.json(body, { status: backendResponse.status, headers });
}

export function setSessionCookies(response: NextResponse, tokens: TokenResponse): void {
  response.cookies.set(ACCESS_COOKIE, tokens.access_token, {
    ...baseCookie,
    path: "/api", // only route handlers need it
    maxAge: tokens.expires_in,
  });
  response.cookies.set(REFRESH_COOKIE, tokens.refresh_token, {
    ...baseCookie,
    path: "/", // proxy.ts checks for it on page requests
    maxAge: REFRESH_TOKEN_MAX_AGE,
  });
}

export function clearSessionCookies(response: NextResponse): void {
  response.cookies.set(ACCESS_COOKIE, "", { ...baseCookie, path: "/api", maxAge: 0 });
  response.cookies.set(REFRESH_COOKIE, "", { ...baseCookie, path: "/", maxAge: 0 });
}
