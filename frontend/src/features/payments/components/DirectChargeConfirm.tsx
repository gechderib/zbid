import { CheckCircle2, Loader2, XCircle } from "lucide-react";
import { useState } from "react";

import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { FieldError, Input, Label } from "@/components/ui/Input";

import { useValidateDirectCharge } from "../hooks";

const FAILED_STATUSES = new Set(["FAILED", "CANCELLED", "EXPIRED"]);

/**
 * Shown right after a direct-charge bid batch is initiated — no redirect, the user never
 * leaves this page. For a USSD-style method this polls on its own (the customer approves a
 * prompt on their phone); for an OTP-style one it waits for the code and submits it once.
 */
export function DirectChargeConfirm({
  internalReference,
  authType,
  onSettled,
  onCancel,
}: {
  internalReference: string;
  authType: string | null;
  onSettled: () => void;
  onCancel: () => void;
}) {
  const isOtp = authType === "OTP";
  const [otpInput, setOtpInput] = useState("");
  const [submittedOtp, setSubmittedOtp] = useState<string | undefined>(
    undefined,
  );

  const { data: payment, isFetching } = useValidateDirectCharge(
    internalReference,
    submittedOtp,
    true,
  );

  const status = payment?.status;
  const isSuccess = status === "SUCCESS";
  const isFailed = status ? FAILED_STATUSES.has(status) : false;
  const otpDidNotWork =
    isOtp &&
    submittedOtp !== undefined &&
    !isFetching &&
    !isSuccess &&
    !isFailed;

  if (isSuccess) {
    return (
      <div className="flex flex-col items-center gap-2 py-6 text-center">
        <div className="flex size-14 items-center justify-center rounded-card-image bg-emerald-600/10 text-emerald-700 dark:text-emerald-400">
          <CheckCircle2 className="size-7" />
        </div>
        <p className="text-label font-semibold text-fg">Payment confirmed</p>
        <p className="text-body text-fg-muted">You're in — good luck!</p>
        <Button className="mt-2" onClick={onSettled}>
          Done
        </Button>
      </div>
    );
  }

  if (isFailed) {
    return (
      <div className="flex flex-col items-center gap-2 py-6 text-center">
        <div className="flex size-14 items-center justify-center rounded-card-image bg-red-600/10 text-red-700 dark:text-red-400">
          <XCircle className="size-7" />
        </div>
        <p className="text-label font-semibold text-fg">
          Payment not completed
        </p>
        <p className="text-body text-fg-muted">
          Status: {status?.toLowerCase()}.
        </p>
        <Button variant="outline" className="mt-2" onClick={onCancel}>
          Try again
        </Button>
      </div>
    );
  }

  if (!isOtp) {
    return (
      <div className="flex flex-col items-center gap-2 py-6 text-center">
        <div className="flex size-14 items-center justify-center rounded-card-image bg-primary/10 text-primary">
          <Loader2 className="size-7 animate-spin" />
        </div>
        <p className="text-label font-semibold text-fg">
          Approve the payment prompt
        </p>
        <p className="text-body text-fg-muted">
          Check your phone for a USSD prompt from your provider and confirm it.
          This page updates automatically.
        </p>
        <Button variant="ghost" className="mt-2" onClick={onCancel}>
          Cancel
        </Button>
      </div>
    );
  }

  return (
    <div className="space-y-3 py-2">
      <p className="text-body text-fg">
        Enter the one-time code your provider sent you to confirm the payment.
      </p>
      {otpDidNotWork && (
        <Alert variant="error">That code didn't work. Try again.</Alert>
      )}
      <div>
        <Label htmlFor="direct-charge-otp">One-time code</Label>
        <Input
          id="direct-charge-otp"
          inputMode="numeric"
          autoComplete="one-time-code"
          value={otpInput}
          onChange={(e) => setOtpInput(e.target.value.replace(/\D/g, ""))}
        />
        <FieldError />
      </div>
      <div className="flex gap-2">
        <Button variant="ghost" onClick={onCancel} className="flex-1">
          Cancel
        </Button>
        <Button
          onClick={() => setSubmittedOtp(otpInput)}
          isLoading={isFetching}
          disabled={!otpInput}
          className="flex-1"
        >
          Confirm
        </Button>
      </div>
    </div>
  );
}
