import { create } from "zustand";

export interface CurrentUser {
  id: string;
  email: string | null;
  phone: string | null;
  status: string;
  mfa_enabled: boolean;
  has_password: boolean;
  roles: string[];
  display_name?: string | null;
}

interface AuthState {
  user: CurrentUser | null;
  /** False until the initial silent-refresh attempt (or Telegram auto-login) has resolved —
   * lets the UI show a loading shell instead of flashing a "logged out" state on load. */
  isReady: boolean;
  setUser: (user: CurrentUser | null) => void;
  setReady: () => void;
}

export const useAuthStore = create<AuthState>((set) => ({
  user: null,
  isReady: false,
  setUser: (user) => set({ user }),
  setReady: () => set({ isReady: true }),
}));
