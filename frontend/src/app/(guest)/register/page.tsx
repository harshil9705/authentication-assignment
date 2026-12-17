"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { useForm } from "react-hook-form";

import { Alert, Field, SubmitButton } from "@/components/form";
import { api } from "@/lib/api-client";
import { applyApiError } from "@/lib/form-errors";
import type { User } from "@/lib/types";
import { registerSchema, type RegisterValues } from "@/lib/validation";
import { useAuthStore } from "@/store/auth-store";

export default function RegisterPage() {
  const router = useRouter();
  const login = useAuthStore((state) => state.login);
  const [formError, setFormError] = useState<string | null>(null);
  const {
    register,
    handleSubmit,
    setError,
    formState: { errors, isSubmitting },
  } = useForm<RegisterValues>({ resolver: zodResolver(registerSchema) });

  const onSubmit = handleSubmit(async ({ name, email, password }) => {
    setFormError(null);
    try {
      await api<User>("auth/register", {
        method: "POST",
        body: JSON.stringify({ name, email, password }),
      });
      await login(email, password);
      router.replace("/dashboard");
    } catch (error) {
      setFormError(
        applyApiError(error, setError, { name: "name", email: "email", password: "password" }),
      );
    }
  });

  return (
    <>
      <h1>Create an account</h1>
      {formError && <Alert>{formError}</Alert>}
      <form onSubmit={onSubmit} noValidate>
        <Field label="Name" autoComplete="name" registration={register("name")} error={errors.name} />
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
          autoComplete="new-password"
          registration={register("password")}
          error={errors.password}
        />
        <Field
          label="Confirm password"
          type="password"
          autoComplete="new-password"
          registration={register("confirmPassword")}
          error={errors.confirmPassword}
        />
        <p className="hint">At least 8 characters, with a letter and a number.</p>
        <SubmitButton loading={isSubmitting} loadingText="Creating account…">
          Create account
        </SubmitButton>
      </form>
      <p className="muted">
        Already have an account? <Link href="/login">Log in</Link>
      </p>
    </>
  );
}
