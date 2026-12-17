"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import Link from "next/link";
import { useState } from "react";
import { useForm } from "react-hook-form";

import { Alert, Field, SubmitButton } from "@/components/form";
import { api } from "@/lib/api-client";
import { applyApiError } from "@/lib/form-errors";
import type { MessageResponse } from "@/lib/types";
import { forgotPasswordSchema, type ForgotPasswordValues } from "@/lib/validation";

export default function ForgotPasswordPage() {
  const [formError, setFormError] = useState<string | null>(null);
  const [sentMessage, setSentMessage] = useState<string | null>(null);
  const {
    register,
    handleSubmit,
    setError,
    formState: { errors, isSubmitting },
  } = useForm<ForgotPasswordValues>({ resolver: zodResolver(forgotPasswordSchema) });

  const onSubmit = handleSubmit(async ({ email }) => {
    setFormError(null);
    try {
      const { message } = await api<MessageResponse>("auth/forgot-password", {
        method: "POST",
        body: JSON.stringify({ email }),
      });
      setSentMessage(message);
    } catch (error) {
      setFormError(applyApiError(error, setError, { email: "email" }));
    }
  });

  return (
    <>
      <h1>Reset your password</h1>
      {sentMessage ? (
        <Alert kind="success">{sentMessage}</Alert>
      ) : (
        <>
          <p className="muted">Enter your email and we&apos;ll send you a reset link.</p>
          {formError && <Alert>{formError}</Alert>}
          <form onSubmit={onSubmit} noValidate>
            <Field
              label="Email"
              type="email"
              autoComplete="email"
              registration={register("email")}
              error={errors.email}
            />
            <SubmitButton loading={isSubmitting} loadingText="Sending…">
              Send reset link
            </SubmitButton>
          </form>
        </>
      )}
      <p className="muted">
        <Link href="/login">Back to log in</Link>
      </p>
    </>
  );
}
