"use client";

import { VerifyEmailBanner } from "@/components/verify-email-banner";
import { formatDate } from "@/lib/format";
import { useAuthStore } from "@/store/auth-store";

import { EditNameForm } from "./edit-name-form";

export default function ProfilePage() {
  const user = useAuthStore((state) => state.user)!;

  return (
    <>
      <h1>Profile</h1>
      {!user.email_verified && <VerifyEmailBanner />}
      <section className="panel">
        <dl className="details">
          <dt>Name</dt>
          <dd>{user.name}</dd>
          <dt>Email</dt>
          <dd>
            {user.email}{" "}
            <span className="badge">{user.email_verified ? "verified" : "unverified"}</span>
          </dd>
          <dt>Role</dt>
          <dd>{user.role}</dd>
          <dt>Member since</dt>
          <dd>
            <time dateTime={user.created_at}>{formatDate(user.created_at)}</time>
          </dd>
        </dl>
      </section>
      {user.email_verified && (
        <section className="panel">
          <h2>Edit name</h2>
          <EditNameForm currentName={user.name} />
        </section>
      )}
    </>
  );
}
