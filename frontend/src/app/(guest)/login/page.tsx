import type { Metadata } from "next";

import { safeRedirectPath } from "@/lib/form-errors";

import { LoginForm } from "./login-form";

export const metadata: Metadata = { title: "Log in" };

export default async function LoginPage({ searchParams }: PageProps<"/login">) {
  const { next, reset } = await searchParams;
  return (
    <LoginForm
      redirectTo={safeRedirectPath(typeof next === "string" ? next : undefined)}
      passwordWasReset={reset === "1"}
    />
  );
}
