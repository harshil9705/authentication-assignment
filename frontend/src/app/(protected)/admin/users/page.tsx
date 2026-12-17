"use client";

import { useEffect, useState } from "react";

import { Alert } from "@/components/form";
import { ApiError, api } from "@/lib/api-client";
import { formatDate } from "@/lib/format";
import type { UserList } from "@/lib/types";
import { useAuthStore } from "@/store/auth-store";

const PAGE_SIZE = 20;

export default function AdminUsersPage() {
  const isAdmin = useAuthStore((state) => state.user?.role === "admin");

  if (!isAdmin) {
    // UX only: the backend enforces the admin role on the endpoint itself.
    return (
      <>
        <h1>Users</h1>
        <Alert>You do not have permission to view this page.</Alert>
      </>
    );
  }
  return <UserTable />;
}

function UserTable() {
  const [page, setPage] = useState(1);
  const [data, setData] = useState<UserList | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    api<UserList>(`users?page=${page}&page_size=${PAGE_SIZE}`)
      .then((result) => {
        if (cancelled) return;
        setData(result);
        setError(null);
      })
      .catch((err: unknown) => {
        if (!cancelled) setError(err instanceof ApiError ? err.message : "Could not load users.");
      });
    return () => {
      cancelled = true;
    };
  }, [page]);

  const totalPages = data ? Math.max(1, Math.ceil(data.total / PAGE_SIZE)) : 1;

  return (
    <>
      <h1>Users</h1>
      {error && <Alert>{error}</Alert>}
      {!data && !error && <p className="muted">Loading users…</p>}
      {data && (
        <>
          <p className="muted">{data.total} registered users</p>
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th scope="col">Name</th>
                  <th scope="col">Email</th>
                  <th scope="col">Role</th>
                  <th scope="col">Verified</th>
                  <th scope="col">Joined</th>
                </tr>
              </thead>
              <tbody>
                {data.items.map((user) => (
                  <tr key={user.id}>
                    <td>{user.name}</td>
                    <td>{user.email}</td>
                    <td>{user.role}</td>
                    <td>{user.email_verified ? "Yes" : "No"}</td>
                    <td>{formatDate(user.created_at)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {totalPages > 1 && (
            <div className="pagination">
              <button
                type="button"
                className="button-secondary"
                onClick={() => setPage((p) => p - 1)}
                disabled={page <= 1}
              >
                Previous
              </button>
              <span>
                Page {page} of {totalPages}
              </span>
              <button
                type="button"
                className="button-secondary"
                onClick={() => setPage((p) => p + 1)}
                disabled={page >= totalPages}
              >
                Next
              </button>
            </div>
          )}
        </>
      )}
    </>
  );
}
