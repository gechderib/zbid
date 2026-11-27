import { useState } from "react";

import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/Card";
import { Input, Label } from "@/components/ui/Input";
import { updateMe } from "@/features/auth/api";
import { getApiErrorMessage } from "@/lib/apiError";
import { useAuthStore } from "@/stores/authStore";

export function ProfilePage() {
  const user = useAuthStore((s) => s.user);
  const setUser = useAuthStore((s) => s.setUser);
  const [displayName, setDisplayName] = useState("");
  const [status, setStatus] = useState<"idle" | "saving" | "saved" | "error">("idle");
  const [error, setError] = useState<string | null>(null);

  if (!user) return null;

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

  return (
    <div className="mx-auto max-w-lg space-y-6">
      <h1 className="text-2xl font-bold text-slate-900">Profile</h1>

      <Card>
        <CardHeader>
          <CardTitle>Account</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <div>
            <Label>Email</Label>
            <p className="text-sm text-slate-700">{user.email ?? "—"}</p>
          </div>
          <div>
            <Label>Phone</Label>
            <p className="text-sm text-slate-700">{user.phone ?? "—"}</p>
          </div>
          <div>
            <Label>Account status</Label>
            <p className="text-sm text-slate-700">{user.status}</p>
          </div>
          <div>
            <Label>Two-factor authentication</Label>
            <p className="text-sm text-slate-700">{user.mfa_enabled ? "Enabled" : "Not enabled"}</p>
          </div>
        </CardContent>
      </Card>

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
    </div>
  );
}
