"use client";

import Link from "next/link";

import { VerifyEmailBanner } from "@/components/verify-email-banner";
import { useAuthStore } from "@/store/auth-store";

export default function DashboardPage() {
  // The protected layout only renders children once the user is loaded.
  const user = useAuthStore((state) => state.user)!;

  return (
    <>
      <h1>Welcome, {user.name}</h1>
      {!user.email_verified && <VerifyEmailBanner />}
      <section className="panel">
        <h2>Your account</h2>
        <ul className="plain-list">
          <li>
            Role: <span className="badge">{user.role}</span>
          </li>
          <li>Email status: {user.email_verified ? "verified" : "not verified"}</li>
        </ul>
        <p>
          <Link href="/profile">View your profile</Link>
          {user.role === "admin" && (
            <>
              {" · "}
              <Link href="/admin/users">Manage users</Link>
            </>
          )}
        </p>
      </section>
    </>
  );
}
