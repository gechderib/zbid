import { zodResolver } from "@hookform/resolvers/zod";
import { LogOut, ShieldCheck, ShieldOff } from "lucide-react";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { useNavigate } from "react-router-dom";

import { Alert } from "@/components/ui/Alert";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/Card";
import { FieldError, Input, Label, PasswordInput } from "@/components/ui/Input";
import { logout as logoutRequest, setPassword, updateMe } from "@/features/auth/api";
import { setPasswordSchema, type SetPasswordFormValues } from "@/features/auth/schemas";
import { setAccessToken } from "@/lib/apiClient";
import { getApiErrorMessage } from "@/lib/apiError";
import { useAuthStore } from "@/stores/authStore";

export function ProfilePage() {
  const user = useAuthStore((s) => s.user);
  const setUser = useAuthStore((s) => s.setUser);
  const navigate = useNavigate();
  const [displayName, setDisplayName] = useState("");
  const [status, setStatus] = useState<"idle" | "saving" | "saved" | "error">("idle");
  const [error, setError] = useState<string | null>(null);
  const [loggingOut, setLoggingOut] = useState(false);
  const [passwordServerError, setPasswordServerError] = useState<string | null>(null);
  const [passwordSaved, setPasswordSaved] = useState(false);
  const passwordForm = useForm<SetPasswordFormValues>({ resolver: zodResolver(setPasswordSchema) });

  if (!user) return null;

  async function handleSetPassword(values: SetPasswordFormValues) {
    setPasswordServerError(null);
    try {
      await setPassword(values.password);
      setUser(user ? { ...user, has_password: true } : null);
      setPasswordSaved(true);
      passwordForm.reset();
    } catch (err) {
      setPasswordServerError(getApiErrorMessage(err, "Couldn't set your password."));
    }
  }

  const identifier = user.phone ?? user.email ?? "zbid user";
  const initial = identifier.charAt(0).toUpperCase();

  async function handleSave() {
    setStatus("saving");
    setError(null);
    try {
      const updated = await updateMe({ display_name: displayName || undefined });
      setUser(updated);
      setStatus("saved");
    } catch (err) {
      setError(getApiErrorMessage(err, "Couldn't save your profile."));
      setStatus("error");
    }
  }

  async function handleLogout() {
    setLoggingOut(true);
    await logoutRequest().catch(() => {});
    setAccessToken(null);
    setUser(null);
    navigate("/");
  }

  return (
    <div className="mx-auto max-w-lg space-y-4 pb-4">
      <div className="relative overflow-hidden rounded-card border border-card-border bg-card p-5 text-fg shadow-card">
        <div className="flex items-center gap-4">
          <div className="flex size-14 shrink-0 items-center justify-center rounded-full bg-primary text-title font-semibold text-primary-on">
            {initial}
          </div>
          <div className="min-w-0">
            <p className="truncate text-label font-semibold text-fg">{identifier}</p>
            {user.email && user.phone && (
              <p className="truncate text-caption text-fg-muted">{user.email}</p>
            )}
            <span className="mt-1.5 inline-flex items-center gap-1.5 rounded-badge bg-chip px-2.5 py-1 text-caption font-semibold text-fg">
              <ShieldCheck className="size-3.5" aria-hidden="true" />
              {user.status === "ACTIVE" ? "Verified bidder" : user.status.replace("_", " ").toLowerCase()}
            </span>
          </div>
        </div>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Account</CardTitle>
        </CardHeader>
        <CardContent className="grid grid-cols-2 gap-4">
          <div>
            <Label>Phone</Label>
            <p className="text-body font-medium text-fg">{user.phone ?? "—"}</p>
          </div>
          {user.email && (
            <div>
              <Label>Email</Label>
              <p className="text-body font-medium text-fg">{user.email}</p>
            </div>
          )}
          <div>
            <Label>Account status</Label>
            <Badge tone={user.status === "ACTIVE" ? "live" : "neutral"}>{user.status}</Badge>
          </div>
          <div>
            <Label>Two-factor authentication</Label>
            <span
              className={`inline-flex items-center gap-1.5 text-body font-medium ${
                user.mfa_enabled ? "text-primary" : "text-fg-muted"
              }`}
            >
              {user.mfa_enabled ? (
                <ShieldCheck className="size-4" />
              ) : (
                <ShieldOff className="size-4" />
              )}
              {user.mfa_enabled ? "Enabled" : "Not enabled"}
            </span>
          </div>
        </CardContent>
      </Card>

      {!user.has_password && (
        <Card>
          <CardHeader>
            <CardTitle>Add a password</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            <p className="text-body text-fg-muted">
              You signed in through Telegram, so you don't have a password yet. Add one to also
              log in through the website with your phone number.
            </p>
            {passwordSaved && <Alert variant="success">Password set.</Alert>}
            {passwordServerError && <Alert variant="error">{passwordServerError}</Alert>}
            <form
              onSubmit={passwordForm.handleSubmit(handleSetPassword)}
              className="space-y-3"
            >
              <div>
                <Label htmlFor="new-password">Password</Label>
                <PasswordInput
                  id="new-password"
                  autoComplete="new-password"
                  maxLength={15}
                  {...passwordForm.register("password")}
                />
                <FieldError>{passwordForm.formState.errors.password?.message}</FieldError>
              </div>
              <div>
                <Label htmlFor="confirm-new-password">Confirm password</Label>
                <PasswordInput
                  id="confirm-new-password"
                  autoComplete="new-password"
                  maxLength={15}
                  {...passwordForm.register("confirmPassword")}
                />
                <FieldError>{passwordForm.formState.errors.confirmPassword?.message}</FieldError>
              </div>
              <Button type="submit" isLoading={passwordForm.formState.isSubmitting}>
                Set password
              </Button>
            </form>
          </CardContent>
        </Card>
      )}

      <Card>
        <CardHeader>
          <CardTitle>Display name</CardTitle>
        </CardHeader>
        <CardContent className="space-y-3">
          {status === "saved" && <Alert variant="success">Saved.</Alert>}
          {status === "error" && error && <Alert variant="error">{error}</Alert>}
          <Input
            placeholder="How should we address you?"
            value={displayName}
            onChange={(e) => setDisplayName(e.target.value)}
          />
          <Button onClick={handleSave} isLoading={status === "saving"}>
            Save
          </Button>
        </CardContent>
      </Card>

      <button
        type="button"
        onClick={handleLogout}
        disabled={loggingOut}
        className="flex w-full items-center justify-center gap-2 rounded-card border border-card-border bg-card px-4 py-3 text-body font-semibold text-red-700 shadow-card transition-colors hover:bg-red-600/10 dark:text-red-400 disabled:opacity-60"
      >
        <LogOut className="size-4" aria-hidden="true" />
        {loggingOut ? "Logging out…" : "Log out"}
      </button>
    </div>
  );
}
