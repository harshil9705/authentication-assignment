"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { useForm } from "react-hook-form";

import { Alert, Field, SubmitButton } from "@/components/form";
import { ApiError, api } from "@/lib/api-client";
import { applyApiError } from "@/lib/form-errors";
import { resetPasswordSchema, type ResetPasswordValues } from "@/lib/validation";

export function ResetPasswordForm({ token }: { token: string }) {
  const router = useRouter();
  const [formError, setFormError] = useState<string | null>(null);
  const [linkInvalid, setLinkInvalid] = useState(false);
  const {
    register,
    handleSubmit,
    setError,
    formState: { errors, isSubmitting },
  } = useForm<ResetPasswordValues>({ resolver: zodResolver(resetPasswordSchema) });

  const onSubmit = handleSubmit(async ({ password }) => {
    setFormError(null);
    try {
      await api<void>("auth/reset-password", {
        method: "POST",
        body: JSON.stringify({ token, new_password: password }),
      });
      router.replace("/login?reset=1");
    } catch (error) {
      setLinkInvalid(error instanceof ApiError && error.code === "INVALID_OR_EXPIRED_TOKEN");
      setFormError(applyApiError(error, setError, { new_password: "password" }));
    }
  });

  return (
    <>
      <h1>Choose a new password</h1>
      {formError && (
        <Alert>
          {formError}{" "}
          {linkInvalid && <Link href="/forgot-password">Request a new link.</Link>}
        </Alert>
      )}
      <form onSubmit={onSubmit} noValidate>
        <Field
          label="New password"
          type="password"
          autoComplete="new-password"
          registration={register("password")}
          error={errors.password}
        />
        <Field
          label="Confirm new password"
          type="password"
          autoComplete="new-password"
          registration={register("confirmPassword")}
          error={errors.confirmPassword}
        />
        <SubmitButton loading={isSubmitting} loadingText="Saving…">
          Set new password
        </SubmitButton>
      </form>
    </>
  );
}
