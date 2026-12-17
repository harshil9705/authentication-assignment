import { NextResponse, type NextRequest } from "next/server";

import { REFRESH_COOKIE } from "@/lib/auth-cookies";
import {
  backendFetch,
  clearSessionCookies,
  errorResponse,
  jsonHeaders,
  relay,
  setSessionCookies,
  type TokenResponse,
} from "@/lib/server/session";

/** Rotates the refresh token. Called by the browser when an API call returns 401. */
export async function POST(request: NextRequest) {
  const refreshToken = request.cookies.get(REFRESH_COOKIE)?.value;
  if (!refreshToken) {
    return errorResponse(401, "NOT_AUTHENTICATED", "Please log in.");
  }

  const backendResponse = await backendFetch("auth/refresh", {
    method: "POST",
    headers: jsonHeaders(request),
    body: JSON.stringify({ refresh_token: refreshToken }),
  });

  if (!backendResponse.ok) {
    const response = await relay(backendResponse);
    // Only a definitive rejection ends the session; a backend outage should not log users out.
    if (backendResponse.status === 401) clearSessionCookies(response);
    return response;
  }

  const tokens = (await backendResponse.json()) as TokenResponse;
  const response = new NextResponse(null, { status: 204 });
  setSessionCookies(response, tokens);
  return response;
}
