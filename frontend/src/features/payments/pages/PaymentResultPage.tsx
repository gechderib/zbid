import { CheckCircle2, Loader2, XCircle } from "lucide-react";
import { useParams } from "react-router-dom";

import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { Card, CardContent } from "@/components/ui/Card";
import { Spinner } from "@/components/ui/Spinner";

import { usePaymentByReference } from "../hooks";

/**
 * This page never decides a payment succeeded on its own — it only reflects whatever the
 * backend's verify-and-apply decided, polling until a terminal status is reached
 * (docs/payment-flow.md §4: "The redirect page must not independently mark a transaction
 * successful").
 */
export function PaymentResultPage() {
  const { reference } = useParams<{ reference: string }>();
  const {
    data: payment,
    isLoading,
    isError,
  } = usePaymentByReference(reference);

  if (isLoading) {
    return (
      <div className="mx-auto max-w-sm text-center">
        <Spinner />
        <p className="text-body text-fg-muted">Checking your payment…</p>
      </div>
    );
  }

  if (isError || !payment) {
    return (
      <div className="mx-auto max-w-sm">
        <Alert variant="error">We couldn't find that payment.</Alert>
      </div>
    );
  }

  const isPending = ![
    "SUCCESS",
    "FAILED",
    "CANCELLED",
    "EXPIRED",
    "REFUNDED",
  ].includes(payment.status);

  return (
    <div className="mx-auto max-w-sm">
      <Card className="animate-fade-in-up">
        <CardContent className="flex flex-col items-center gap-3 pt-8 pb-8 text-center">
          {isPending && (
            <>
              <div className="flex size-16 items-center justify-center rounded-card-image bg-primary/10 text-primary">
                <Loader2 className="size-8 animate-spin" />
              </div>
              <p className="text-label font-semibold text-fg">
                Waiting for payment confirmation…
              </p>
              <p className="text-body text-fg-muted">
                This usually takes a few seconds.
              </p>
            </>
          )}
          {payment.status === "SUCCESS" && (
            <>
              <div className="flex size-16 items-center justify-center rounded-card-image bg-emerald-600/10 text-emerald-700 dark:text-emerald-400">
                <CheckCircle2 className="size-8" />
              </div>
              <p className="text-label font-semibold text-fg">
                Payment confirmed
              </p>
              <p className="text-body text-fg-muted">You're in — good luck!</p>
              <Button asChild className="mt-2">
                <a href={`/draws/${payment.purpose_ref_id}`}>View draw</a>
              </Button>
            </>
          )}
          {["FAILED", "CANCELLED", "EXPIRED"].includes(payment.status) && (
            <>
              <div className="flex size-16 items-center justify-center rounded-card-image bg-red-600/10 text-red-700 dark:text-red-400">
                <XCircle className="size-8" />
              </div>
              <p className="text-label font-semibold text-fg">
                Payment not completed
              </p>
              <p className="text-body text-fg-muted">
                Status: {payment.status.toLowerCase()}. You can try joining
                again.
              </p>
              <Button asChild variant="outline" className="mt-2">
                <a href={`/draws/${payment.purpose_ref_id}`}>Back to draw</a>
              </Button>
            </>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
