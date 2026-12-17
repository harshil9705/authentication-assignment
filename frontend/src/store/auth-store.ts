import { create } from "zustand";

import { api, setSessionExpiredHandler, sessionRequest } from "@/lib/api-client";
import type { User } from "@/lib/types";

type AuthStatus = "idle" | "loading" | "authenticated" | "unauthenticated";

interface AuthState {
  user: User | null;
  status: AuthStatus;
  /** Fetch the current user; used on first load of a protected page and after login. */
  loadUser: () => Promise<void>;
  setUser: (user: User) => void;
  login: (email: string, password: string) => Promise<void>;
  logout: () => Promise<void>;
  /** Forget the user locally (the session is already gone server-side). */
  clear: () => void;
}

/**
 * Holds only the public profile in memory. Tokens never live here: they are
 * httpOnly cookies managed by the Next.js route handlers.
 */
export const useAuthStore = create<AuthState>()((set, get) => ({
  user: null,
  status: "idle",

  loadUser: async () => {
    if (get().status === "loading") return;
    set({ status: "loading" });
    try {
      const user = await api<User>("users/me");
      set({ user, status: "authenticated" });
    } catch {
      set({ user: null, status: "unauthenticated" });
    }
  },

  setUser: (user) => set({ user, status: "authenticated" }),

  login: async (email, password) => {
    await sessionRequest("login", { email, password });
    await get().loadUser();
  },

  logout: async () => {
    try {
      await sessionRequest("logout");
    } finally {
      get().clear();
    }
  },

  clear: () => set({ user: null, status: "unauthenticated" }),
}));

setSessionExpiredHandler(() => useAuthStore.getState().clear());
