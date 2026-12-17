"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { useForm } from "react-hook-form";

import { Alert, Field, SubmitButton } from "@/components/form";
import { applyApiError } from "@/lib/form-errors";
import { loginSchema, type LoginValues } from "@/lib/validation";
import { useAuthStore } from "@/store/auth-store";

interface LoginFormProps {
  redirectTo: string;
  passwordWasReset: boolean;
}

export function LoginForm({ redirectTo, passwordWasReset }: LoginFormProps) {
  const router = useRouter();
  const login = useAuthStore((state) => state.login);
  const [formError, setFormError] = useState<string | null>(null);
  const {
    register,
    handleSubmit,
    setError,
    formState: { errors, isSubmitting },
  } = useForm<LoginValues>({ resolver: zodResolver(loginSchema) });

  const onSubmit = handleSubmit(async ({ email, password }) => {
    setFormError(null);
    try {
      await login(email, password);
      router.replace(redirectTo);
    } catch (error) {
      setFormError(applyApiError(error, setError, { email: "email", password: "password" }));
    }
  });

  return (
    <>
      <h1>Log in</h1>
      {passwordWasReset && (
        <Alert kind="success">Your password has been reset. Log in with your new password.</Alert>
      )}
      {formError && <Alert>{formError}</Alert>}
      <form onSubmit={onSubmit} noValidate>
        <Field
          label="Email"
          type="email"
          autoComplete="email"
          registration={register("email")}
          error={errors.email}
        />
        <Field
          label="Password"
          type="password"
          autoComplete="current-password"
          registration={register("password")}
          error={errors.password}
        />
        <SubmitButton loading={isSubmitting} loadingText="Logging in…">
          Log in
        </SubmitButton>
      </form>
      <p className="muted">
        <Link href="/forgot-password">Forgot your password?</Link>
      </p>
      <p className="muted">
        No account yet? <Link href="/register">Create one</Link>
      </p>
    </>
  );
}
