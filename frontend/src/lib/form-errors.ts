import type { FieldValues, Path, UseFormSetError } from "react-hook-form";

import { ApiError } from "@/lib/api-client";

const FALLBACK_MESSAGE = "Something went wrong. Please try again.";

/**
 * Attach backend validation errors to matching form fields and return a
 * message for the form-level alert (or null if every error landed on a field).
 */
export function applyApiError<T extends FieldValues>(
  error: unknown,
  setError: UseFormSetError<T>,
  fieldMap: Partial<Record<string, Path<T>>> = {},
): string | null {
  if (!(error instanceof ApiError)) return FALLBACK_MESSAGE;

  let unmatched = error.fieldErrors.length === 0;
  for (const { field, message } of error.fieldErrors) {
    const target = field ? fieldMap[field] : undefined;
    if (target) {
      setError(target, { type: "server", message });
    } else {
      unmatched = true;
    }
  }
  return unmatched ? error.message : null;
}

/** Only allow same-origin relative paths after login (prevents open redirects). */
export function safeRedirectPath(next: string | undefined, fallback = "/dashboard"): string {
  if (!next || !next.startsWith("/") || next.startsWith("//") || next.startsWith("/\\")) {
    return fallback;
  }
  return next;
}
