"use client";

import { usePathname, useRouter } from "next/navigation";
import { useEffect } from "react";

import { NavBar } from "@/components/nav-bar";
import { useAuthStore } from "@/store/auth-store";

/**
 * Layout guard for every page in this group. proxy.ts already redirects visitors
 * without a session cookie; this catches sessions that turn out to be invalid
 * (e.g. revoked) and loads the user into the global store.
 */
export default function ProtectedLayout({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const pathname = usePathname();
  const status = useAuthStore((state) => state.status);
  const loadUser = useAuthStore((state) => state.loadUser);

  useEffect(() => {
    if (status === "idle") void loadUser();
  }, [status, loadUser]);

  useEffect(() => {
    if (status === "unauthenticated") {
      router.replace(`/login?next=${encodeURIComponent(pathname)}`);
    }
  }, [status, router, pathname]);

  if (status !== "authenticated") {
    return (
      <main className="page-loading" aria-live="polite">
        Loading…
      </main>
    );
  }

  return (
    <>
      <NavBar />
      <main className="container">{children}</main>
    </>
  );
}
