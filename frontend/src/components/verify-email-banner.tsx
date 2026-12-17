"use client";

import { useState } from "react";

import { Alert } from "@/components/form";
import { ApiError, api } from "@/lib/api-client";
import type { MessageResponse } from "@/lib/types";

export function VerifyEmailBanner() {
  const [state, setState] = useState<"idle" | "sending" | "sent" | "error">("idle");
  const [message, setMessage] = useState<string | null>(null);

  async function resend() {
    setState("sending");
    try {
      const response = await api<MessageResponse>("auth/verify-email/resend", { method: "POST" });
      setMessage(response.message);
      setState("sent");
    } catch (error) {
      setMessage(error instanceof ApiError ? error.message : "Could not send the email.");
      setState("error");
    }
  }

  return (
    <Alert kind="info">
      <strong>Please verify your email address.</strong> Until you do, you can&apos;t edit your
      profile. We sent you a link when you signed up (in development it is printed in the backend
      log).{" "}
      {state === "sent" || state === "error" ? (
        <span>{message}</span>
      ) : (
        <button type="button" className="link-button" onClick={resend} disabled={state === "sending"}>
          {state === "sending" ? "Sending…" : "Resend the link"}
        </button>
      )}
    </Alert>
  );
}
