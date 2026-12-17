import { NextResponse, type NextRequest } from "next/server";

import { REFRESH_COOKIE } from "@/lib/auth-cookies";
import { backendFetch, clearSessionCookies, jsonHeaders } from "@/lib/server/session";

/** Revokes the refresh token server-side and clears the cookies. */
export async function POST(request: NextRequest) {
  const refreshToken = request.cookies.get(REFRESH_COOKIE)?.value;
  if (refreshToken) {
    // Best effort: the cookies are cleared even if the backend cannot be reached.
    await backendFetch("auth/logout", {
      method: "POST",
      headers: jsonHeaders(request),
      body: JSON.stringify({ refresh_token: refreshToken }),
    });
  }
  const response = new NextResponse(null, { status: 204 });
  clearSessionCookies(response);
  return response;
}
