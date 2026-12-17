import type { ApiErrorBody, FieldError } from "@/lib/types";

export class ApiError extends Error {
  constructor(
    readonly status: number,
    readonly code: string,
    message: string,
    readonly fieldErrors: FieldError[] = [],
  ) {
    super(message);
    this.name = "ApiError";
  }
}

type SessionExpiredHandler = () => void;
let onSessionExpired: SessionExpiredHandler = () => {};

/** Registered by the auth store so an unrecoverable 401 signs the user out. */
export function setSessionExpiredHandler(handler: SessionExpiredHandler): void {
  onSessionExpired = handler;
}

// Single-flight: if several requests hit 401 at once, they all wait on one refresh
// instead of each rotating the refresh token (which the backend treats as reuse).
let refreshInFlight: Promise<boolean> | null = null;

function refreshSession(): Promise<boolean> {
  refreshInFlight ??= fetch("/api/auth/refresh", { method: "POST" })
    .then((response) => response.ok)
    .catch(() => false)
    .finally(() => {
      refreshInFlight = null;
    });
  return refreshInFlight;
}

async function request(url: string, init: RequestInit): Promise<Response> {
  try {
    return await fetch(url, {
      ...init,
      headers: { "content-type": "application/json", ...init.headers },
    });
  } catch {
    throw new ApiError(0, "NETWORK_ERROR", "Network error. Check your connection and try again.");
  }
}

async function parse<T>(response: Response): Promise<T> {
  if (response.status === 204) return undefined as T;
  const body = await response.json().catch(() => null);
  if (response.ok) return body as T;

  const error = (body as ApiErrorBody | null)?.error;
  throw new ApiError(
    response.status,
    error?.code ?? "UNKNOWN_ERROR",
    error?.message ?? "Something went wrong. Please try again.",
    error?.details ?? [],
  );
}

/**
 * Call the backend through the Next.js proxy (`/api/backend/<path>`).
 * An expired access token is refreshed transparently and the request retried once.
 */
export async function api<T>(path: string, init: RequestInit = {}): Promise<T> {
  const url = `/api/backend/${path}`;
  let response = await request(url, init);

  if (response.status === 401 && (await refreshSession())) {
    response = await request(url, init);
  }
  if (response.status === 401) {
    onSessionExpired();
  }
  return parse<T>(response);
}

/** Calls to our own session route handlers (login/logout), which never retry. */
export async function sessionRequest(path: "login" | "logout", body?: unknown): Promise<void> {
  const response = await request(`/api/auth/${path}`, {
    method: "POST",
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  return parse<void>(response);
}
