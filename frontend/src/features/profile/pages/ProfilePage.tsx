import { zodResolver } from "@hookform/resolvers/zod";
import {
  ChevronRight,
  LayoutDashboard,
  LogOut,
  Receipt,
  ShieldCheck,
  User as UserIcon,
} from "lucide-react";
import { useEffect, useState } from "react";
import type { ReactNode } from "react";
import { useForm } from "react-hook-form";
import { Link, useNavigate } from "react-router-dom";

import { PageHeader } from "@/components/PageHeader";
import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import {
  FieldError,
  Label,
  PasswordInput,
  TabInput,
} from "@/components/ui/Input";
import { Sheet } from "@/components/ui/Sheet";
import {
  fetchMe,
  logout as logoutRequest,
  setPassword,
  updateMe,
} from "@/features/auth/api";
import {
  setPasswordSchema,
  type SetPasswordFormValues,
} from "@/features/auth/schemas";
import { setAccessToken } from "@/lib/apiClient";
import { cn } from "@/lib/cn";
import { getApiErrorMessage } from "@/lib/apiError";
import { hasAdminAccess } from "@/lib/roles";
import { useAuthStore } from "@/stores/authStore";

/** 251912345679 -> +251 912 345 679 */
function formatPhone(phone: string): string {
  const m = phone.match(/^251(\d{3})(\d{3})(\d{3})$/);
  return m ? `+251 ${m[1]} ${m[2]} ${m[3]}` : phone;
}

const ROW =
  "flex min-h-14 w-full items-center gap-3 px-4 text-left text-label font-medium text-fg";

function Group({ label, children }: { label?: string; children: ReactNode }) {
  return (
    <section>
      {label && (
        <h2 className="mb-2 ml-1 text-caption font-semibold uppercase tracking-wide text-fg-muted">
          {label}
        </h2>
      )}
      <div className="divide-y divide-card-border overflow-hidden rounded-card border border-card-border bg-card shadow-card">
        {children}
      </div>
    </section>
  );
}

/** A tappable settings row: label on the left, current value and a chevron on the right. */
function ActionRow({
  label,
  value,
  icon,
  onClick,
  to,
}: {
  label: string;
  value?: string;
  icon?: ReactNode;
  onClick?: () => void;
  to?: string;
}) {
  const content = (
    <>
      {icon}
      <span className="flex-1">{label}</span>
      {value && (
        <span className="text-body font-normal text-fg-muted">{value}</span>
      )}
      <ChevronRight
        className="size-[18px] text-fg-muted/70"
        aria-hidden="true"
      />
    </>
  );
  const cls = cn(ROW, "transition-colors hover:bg-fg/[0.03]");
  return to ? (
    <Link to={to} className={cls}>
      {content}
    </Link>
  ) : (
    <button type="button" onClick={onClick} className={cls}>
      {content}
    </button>
  );
}

function DisplayNameSheet({
  open,
  onOpenChange,
}: {
  open: boolean;
  onOpenChange: (open: boolean) => void;
}) {
  const user = useAuthStore((s) => s.user);
  const setUser = useAuthStore((s) => s.setUser);
  const [name, setName] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Start from the saved name each time the sheet opens.
  useEffect(() => {
    if (open) {
      setName(user?.display_name ?? "");
      setError(null);
    }
  }, [open, user?.display_name]);

  async function save() {
    setSaving(true);
    setError(null);
    try {
      setUser(await updateMe({ display_name: name.trim() }));
      onOpenChange(false);
    } catch (err) {
      setError(getApiErrorMessage(err, "Couldn't save your name."));
    } finally {
      setSaving(false);
    }
  }

  return (
    <Sheet
      open={open}
      onOpenChange={onOpenChange}
      title="Display name"
      description="This is how we greet you. Other bidders never see it."
    >
      <form
        onSubmit={(e) => {
          e.preventDefault();
          void save();
        }}
        className="space-y-5"
      >
        {error && <Alert variant="error">{error}</Alert>}
        <TabInput
          tab="Name"
          aria-label="Name"
          autoFocus
          maxLength={100}
          placeholder="Your name"
          value={name}
          onChange={(e) => setName(e.target.value)}
        />
        <Button type="submit" size="lg" isLoading={saving} className="w-full">
          Save
        </Button>
      </form>
    </Sheet>
  );
}

function PasswordSheet({
  open,
  onOpenChange,
}: {
  open: boolean;
  onOpenChange: (open: boolean) => void;
}) {
  const user = useAuthStore((s) => s.user);
  const setUser = useAuthStore((s) => s.setUser);
  const [serverError, setServerError] = useState<string | null>(null);
  const form = useForm<SetPasswordFormValues>({
    resolver: zodResolver(setPasswordSchema),
  });

  async function onSubmit(values: SetPasswordFormValues) {
    setServerError(null);
    try {
      await setPassword(values.password);
      setUser(user ? { ...user, has_password: true } : null);
      form.reset();
      onOpenChange(false);
    } catch (err) {
      setServerError(getApiErrorMessage(err, "Couldn't set your password."));
    }
  }

  return (
    <Sheet
      open={open}
      onOpenChange={onOpenChange}
      title="Add a password"
      description="Use it to log in on the website with your phone number."
    >
      <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-4">
        {serverError && <Alert variant="error">{serverError}</Alert>}
        <div>
          <Label htmlFor="new-password">Password</Label>
          <PasswordInput
            id="new-password"
            autoComplete="new-password"
            maxLength={15}
            aria-invalid={Boolean(form.formState.errors.password)}
            {...form.register("password")}
          />
          <FieldError>{form.formState.errors.password?.message}</FieldError>
        </div>
        <div>
          <Label htmlFor="confirm-new-password">Confirm password</Label>
          <PasswordInput
            id="confirm-new-password"
            autoComplete="new-password"
            maxLength={15}
            aria-invalid={Boolean(form.formState.errors.confirmPassword)}
            {...form.register("confirmPassword")}
          />
          <FieldError>
            {form.formState.errors.confirmPassword?.message}
          </FieldError>
        </div>
        <Button
          type="submit"
          size="lg"
          isLoading={form.formState.isSubmitting}
          className="w-full"
        >
          Set password
        </Button>
      </form>
    </Sheet>
  );
}

export function ProfilePage() {
  const user = useAuthStore((s) => s.user);
  const setUser = useAuthStore((s) => s.setUser);
  const navigate = useNavigate();
  const [sheet, setSheet] = useState<"name" | "password" | null>(null);
  const [loggingOut, setLoggingOut] = useState(false);

  // The login response doesn't carry the display name; /me does.
  useEffect(() => {
    let live = true;
    fetchMe()
      .then((me) => live && setUser(me))
      .catch(() => {});
    return () => {
      live = false;
    };
  }, [setUser]);

  if (!user) return null;

  const identifier = user.phone
    ? formatPhone(user.phone)
    : (user.email ?? "zbid user");

  async function handleLogout() {
    setLoggingOut(true);
    await logoutRequest().catch(() => {});
    setAccessToken(null);
    setUser(null);
    navigate("/");
  }

  return (
    <div>
      <PageHeader title="Profile" />
      <div className="space-y-6 pb-4">
        <div className="flex items-center gap-4 px-1">
          <div className="flex size-16 shrink-0 items-center justify-center rounded-full bg-primary text-primary-on">
            <UserIcon className="size-7" aria-hidden="true" />
          </div>
          <div className="min-w-0">
            <p className="tick truncate text-card-title text-fg">
              {identifier}
            </p>
            {user.email && user.phone && (
              <p className="truncate text-body text-fg-muted">{user.email}</p>
            )}
            <p className="mt-1 inline-flex items-center gap-1.5 text-caption font-semibold text-primary">
              <ShieldCheck className="size-4" aria-hidden="true" />
              {user.status === "ACTIVE"
                ? "Verified bidder"
                : user.status.replace("_", " ").toLowerCase()}
            </p>
          </div>
        </div>

        <Group label="Account">
          <ActionRow
            label="Display name"
            value={user.display_name || "Add"}
            onClick={() => setSheet("name")}
          />
          {!user.has_password && (
            <ActionRow
              label="Password"
              value="Add"
              onClick={() => setSheet("password")}
            />
          )}
          <div className={ROW}>
            <span className="flex-1">Two-factor authentication</span>
            <span className="text-body font-normal text-fg-muted">
              {user.mfa_enabled ? "On" : "Off"}
            </span>
          </div>
        </Group>

        <Group>
          <ActionRow
            label="Payments"
            icon={
              <Receipt className="size-5 text-fg-muted" aria-hidden="true" />
            }
            to="/me/payments"
          />
          {hasAdminAccess(user.roles) && (
            <ActionRow
              label="Admin dashboard"
              icon={
                <LayoutDashboard
                  className="size-5 text-fg-muted"
                  aria-hidden="true"
                />
              }
              to="/admin/auctions"
            />
          )}
        </Group>

        <button
          type="button"
          onClick={handleLogout}
          disabled={loggingOut}
          className="flex h-12 w-full items-center justify-center gap-2 rounded-button border border-card-border bg-card text-label font-medium text-red-700 shadow-card transition-colors hover:bg-red-600/10 disabled:opacity-60 dark:text-red-400"
        >
          <LogOut className="size-[18px]" aria-hidden="true" />
          {loggingOut ? "Logging out…" : "Log out"}
        </button>
      </div>

      <DisplayNameSheet
        open={sheet === "name"}
        onOpenChange={(o) => setSheet(o ? "name" : null)}
      />
      <PasswordSheet
        open={sheet === "password"}
        onOpenChange={(o) => setSheet(o ? "password" : null)}
      />
    </div>
  );
}
