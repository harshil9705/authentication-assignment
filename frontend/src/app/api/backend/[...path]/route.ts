import type { NextRequest } from "next/server";

import { ACCESS_COOKIE } from "@/lib/auth-cookies";
import { backendFetch, errorResponse, jsonHeaders, relay } from "@/lib/server/session";

// These exchange raw tokens and have dedicated handlers that keep the tokens in cookies.
const TOKEN_ENDPOINTS = new Set(["auth/login", "auth/refresh", "auth/logout"]);

/**
 * Forwards browser requests to the backend, attaching the access token from the
 * httpOnly cookie. A 401 is passed through so the client can refresh and retry.
 */
async function forward(request: NextRequest, ctx: RouteContext<"/api/backend/[...path]">) {
  const { path } = await ctx.params;
  if (path.some((segment) => segment === "." || segment === ".." || segment.includes("/"))) {
    return errorResponse(400, "BAD_REQUEST", "Invalid path.");
  }
  const target = path.join("/");
  if (TOKEN_ENDPOINTS.has(target)) {
    return errorResponse(404, "NOT_FOUND", "Not found.");
  }

  const headers = jsonHeaders(request);
  const accessToken = request.cookies.get(ACCESS_COOKIE)?.value;
  if (accessToken) headers.set("authorization", `Bearer ${accessToken}`);

  const hasBody = request.method !== "GET" && request.method !== "HEAD";
  const backendResponse = await backendFetch(`${target}${request.nextUrl.search}`, {
    method: request.method,
    headers,
    body: hasBody ? await request.text() : undefined,
  });
  return relay(backendResponse);
}

export { forward as DELETE, forward as GET, forward as PATCH, forward as POST, forward as PUT };
