import { useEffect, useState } from "react";

import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { Input, Label } from "@/components/ui/Input";
import { Spinner } from "@/components/ui/Spinner";
import { getApiErrorMessage } from "@/lib/apiError";

import { useAdminSettings, useUpdateAppSettings } from "../hooks";

export function AdminSettingsPage() {
  const { data, isLoading, isError } = useAdminSettings();
  const update = useUpdateAppSettings();

  const [maxBidsPerBatch, setMaxBidsPerBatch] = useState("");
  const [maintenanceMode, setMaintenanceMode] = useState(false);
  const [maintenanceMessage, setMaintenanceMessage] = useState("");

  useEffect(() => {
    if (!data) return;
    setMaxBidsPerBatch(String(data.app_settings.max_bids_per_batch));
    setMaintenanceMode(data.app_settings.maintenance_mode);
    setMaintenanceMessage(data.app_settings.maintenance_message ?? "");
  }, [data]);

  if (isLoading) return <Spinner />;
  if (isError || !data)
    return (
      <p className="text-sm text-red-700 dark:text-red-400">
        Couldn't load settings.
      </p>
    );

  return (
    <section className="max-w-xl space-y-6">
      <h1 className="text-xl font-semibold text-fg">Settings</h1>

      {update.isError && (
        <Alert variant="error">
          {getApiErrorMessage(update.error, "Couldn't save those settings.")}
        </Alert>
      )}
      {update.isSuccess && <Alert variant="success">Saved.</Alert>}

      <form
        className="space-y-4 rounded-xl border border-card-border bg-card p-4"
        onSubmit={(e) => {
          e.preventDefault();
          update.mutate({
            max_bids_per_batch: Number(maxBidsPerBatch),
            maintenance_mode: maintenanceMode,
            maintenance_message: maintenanceMessage || null,
          });
        }}
      >
        <div>
          <Label htmlFor="max-bids-per-batch">Max bids per batch request</Label>
          <Input
            id="max-bids-per-batch"
            type="number"
            min={1}
            max={200}
            value={maxBidsPerBatch}
            onChange={(e) => setMaxBidsPerBatch(e.target.value)}
          />
          <p className="mt-1 text-xs text-fg-muted">
            How many different bid amounts a customer can submit in one checkout
            (hard ceiling: 200).
          </p>
        </div>

        <label className="flex items-center gap-2 text-sm text-fg">
          <input
            type="checkbox"
            checked={maintenanceMode}
            onChange={(e) => setMaintenanceMode(e.target.checked)}
          />
          Show a maintenance banner to customers
        </label>

        {maintenanceMode && (
          <div>
            <Label htmlFor="maintenance-message">Banner message</Label>
            <Input
              id="maintenance-message"
              value={maintenanceMessage}
              onChange={(e) => setMaintenanceMessage(e.target.value)}
              placeholder="We're making some improvements — things may be slow."
            />
          </div>
        )}

        <Button type="submit" isLoading={update.isPending}>
          Save
        </Button>
      </form>

      <div className="rounded-xl border border-card-border bg-card p-4">
        <h2 className="mb-2 font-semibold text-fg">Security (read-only)</h2>
        <p className="mb-2 text-xs text-fg-muted">
          These come from the server's environment configuration — changing them
          means editing the deployment's environment and restarting, not a form
          here.
        </p>
        <div className="space-y-1 text-sm">
          <div className="flex justify-between">
            <span className="text-fg-muted">Admin network restriction</span>
            <span className="font-medium text-fg">
              {data.security_config.admin_access_restriction_enabled
                ? "Enabled"
                : "Disabled"}
            </span>
          </div>
          <div>
            <span className="text-fg-muted">Allowed networks:</span>{" "}
            <span className="text-xs text-fg">
              {data.security_config.admin_allowed_networks.join(", ") || "none"}
            </span>
          </div>
        </div>
      </div>
    </section>
  );
}
