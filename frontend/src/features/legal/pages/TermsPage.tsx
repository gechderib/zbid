import { Alert } from "@/components/ui/Alert";

export function TermsPage() {
  return (
    <div className="mx-auto max-w-2xl space-y-4">
      <h1 className="text-2xl font-semibold text-fg">Terms and Conditions</h1>
      <Alert variant="info">
        This is a draft template, not reviewed legal copy. zbid's actual terms
        must be confirmed by qualified legal counsel — including how a paid
        lowest-unique-bid game is classified under applicable law — before this
        page is used in production (see docs/assumptions.md).
      </Alert>
      <div className="space-y-4 text-sm text-fg">
        <section>
          <h2 className="font-semibold text-fg">1. Eligibility</h2>
          <p>
            You must create an account and meet any applicable age and residency
            requirements to participate in an auction.
          </p>
        </section>
        <section>
          <h2 className="font-semibold text-fg">2. How auctions work</h2>
          <p>
            Each auction publishes its own rules — participation fee, bid range,
            and no-winner/tie-break policy — before you join. Submitting a bid
            means you accept that auction's specific rules as shown on its
            details page.
          </p>
        </section>
        <section>
          <h2 className="font-semibold text-fg">3. Payments</h2>
          <p>
            Participation fees are processed by our payment provider. A payment
            is only considered successful once confirmed by our systems,
            independent of any redirect you see in your browser.
          </p>
        </section>
        <section>
          <h2 className="font-semibold text-fg">4. Results</h2>
          <p>
            Winners are determined by our backend using the rules published for
            that auction at the time it opened. Results are final once
            published.
          </p>
        </section>
      </div>
    </div>
  );
}
