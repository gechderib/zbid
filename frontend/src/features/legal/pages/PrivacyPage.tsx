import { Alert } from "@/components/ui/Alert";

export function PrivacyPage() {
  return (
    <div className="mx-auto max-w-2xl space-y-4">
      <h1 className="text-2xl font-semibold text-fg">Privacy Policy</h1>
      <Alert variant="info">
        This is a draft template, not reviewed legal copy — confirm with legal
        counsel before production use (see docs/assumptions.md and
        docs/security.md).
      </Alert>
      <div className="space-y-4 text-sm text-fg">
        <section>
          <h2 className="font-semibold text-fg">What we collect</h2>
          <p>
            Account details you provide (email or phone, and a Telegram identity
            if you link one), auction participation and bid records, and payment
            confirmation details from our payment provider. We never collect
            your payment card or mobile money PIN — that happens entirely on the
            payment provider's side.
          </p>
        </section>
        <section>
          <h2 className="font-semibold text-fg">How we use it</h2>
          <p>
            To run auctions fairly, confirm payments, prevent fraud and abuse,
            and contact you about your account or a prize you've won.
          </p>
        </section>
        <section>
          <h2 className="font-semibold text-fg">What we never do</h2>
          <p>
            We never show your bids to other participants, and we never sell
            your personal information to third parties.
          </p>
        </section>
      </div>
    </div>
  );
}
