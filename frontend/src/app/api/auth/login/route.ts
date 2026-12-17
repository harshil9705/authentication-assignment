import { NextResponse, type NextRequest } from "next/server";

import {
  backendFetch,
  jsonHeaders,
  relay,
  setSessionCookies,
  type TokenResponse,
} from "@/lib/server/session";

/** Logs in and stores the tokens in httpOnly cookies; the browser never sees them. */
export async function POST(request: NextRequest) {
  const backendResponse = await backendFetch("auth/login", {
    method: "POST",
    headers: jsonHeaders(request),
    body: await request.text(),
  });
  if (!backendResponse.ok) return relay(backendResponse);

  const tokens = (await backendResponse.json()) as TokenResponse;
  const response = new NextResponse(null, { status: 204 });
  setSessionCookies(response, tokens);
  return response;
}
