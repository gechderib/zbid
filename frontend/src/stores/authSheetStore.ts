import { create } from "zustand";

export type AuthSheetMode = "login" | "register";

interface AuthSheetState {
  mode: AuthSheetMode | null;
  /** One-line message shown above the form (e.g. after creating an account). */
  notice: string | null;
  /** Where to go once logged in, when the sheet was opened by a deep link or protected route. */
  returnTo: string | null;
  open: (mode: AuthSheetMode, opts?: { notice?: string; returnTo?: string }) => void;
  close: () => void;
}

/** Log in and sign up are a bottom sheet over whatever screen the visitor is on. */
export const useAuthSheet = create<AuthSheetState>((set) => ({
  mode: null,
  notice: null,
  returnTo: null,
  open: (mode, opts) =>
    set((s) => ({
      mode,
      notice: opts?.notice ?? null,
      returnTo: opts?.returnTo ?? s.returnTo,
    })),
  close: () => set({ mode: null, notice: null, returnTo: null }),
}));
