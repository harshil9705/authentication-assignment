import type { Metadata } from "next";
import Link from "next/link";

import { Alert } from "@/components/form";

import { ResetPasswordForm } from "./reset-password-form";

export const metadata: Metadata = { title: "Choose a new password" };

export default async function ResetPasswordPage({ searchParams }: PageProps<"/reset-password">) {
  const { token } = await searchParams;
  if (typeof token !== "string" || !token) {
    return (
      <>
        <h1>Choose a new password</h1>
        <Alert>This reset link is missing its token.</Alert>
        <p className="muted">
          <Link href="/forgot-password">Request a new link</Link>
        </p>
      </>
    );
  }
  return <ResetPasswordForm token={token} />;
}
