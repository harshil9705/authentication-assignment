"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";

import { Alert } from "@/components/form";
import { ApiError, api } from "@/lib/api-client";
import type { MessageResponse } from "@/lib/types";

type Result = { kind: "success" | "error"; message: string };

const MISSING_TOKEN: Result = { kind: "error", message: "This verification link is incomplete." };

export function VerifyEmail({ token }: { token: string }) {
  const [result, setResult] = useState<Result | null>(token ? null : MISSING_TOKEN);
  // The token is single-use, so guard against React running the effect twice in dev.
  const submitted = useRef(false);

  useEffect(() => {
    if (!token || submitted.current) return;
    submitted.current = true;
    api<MessageResponse>("auth/verify-email", {
      method: "POST",
      body: JSON.stringify({ token }),
    })
      .then(({ message }) => setResult({ kind: "success", message }))
      .catch((error: unknown) =>
        setResult({
          kind: "error",
          message: error instanceof ApiError ? error.message : "Verification failed.",
        }),
      );
  }, [token]);

  return (
    <>
      <h1>Email verification</h1>
      {result ? (
        <Alert kind={result.kind}>{result.message}</Alert>
      ) : (
        <p className="muted" aria-live="polite">
          Verifying your email…
        </p>
      )}
      <p className="muted">
        <Link href="/dashboard">Go to your dashboard</Link>
      </p>
    </>
  );
}
