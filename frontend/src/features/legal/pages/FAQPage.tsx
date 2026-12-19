const FAQS = [
  {
    q: "How does a lowest-unique-bid auction work?",
    a: 'Each participant submits one private bid within the auction\'s allowed range. When the auction closes, we count how many participants chose each amount. Amounts chosen by exactly one participant are "unique." The lowest unique amount wins the prize.',
  },
  {
    q: "What if nobody's bid is unique?",
    a: "Each auction has a published fallback rule, shown on its details page before you join — either the lowest overall bid wins, or the draw closes without a winner, depending on how that auction is configured.",
  },
  {
    q: "Can I see other people's bids?",
    a: "No. Bids are private before and after the auction closes — only the final winning amount is published in the results.",
  },
  {
    q: "Do I get my entry fee back if I don't win?",
    a: "This depends on the auction's refund policy, shown on its details page. Some auctions refund the entry fee if there's no winner; most treat it as the cost of entry.",
  },
  {
    q: "How do I pay?",
    a: "Payments are processed securely through Chapa. You're redirected to Chapa's hosted checkout and never enter payment details on zbid directly.",
  },
  {
    q: "Can I use zbid inside Telegram?",
    a: "Yes — zbid works as a Telegram Mini App with the same features as the website.",
  },
];

export function FAQPage() {
  return (
    <div className="mx-auto max-w-2xl space-y-6">
      <h1 className="text-2xl font-semibold text-fg">
        Frequently asked questions
      </h1>
      <div className="space-y-3">
        {FAQS.map(({ q, a }) => (
          <details
            key={q}
            className="group rounded-lg border border-card-border bg-card p-4"
          >
            <summary className="cursor-pointer list-none font-medium text-fg group-open:text-primary">
              {q}
            </summary>
            <p className="mt-2 text-sm text-fg-muted">{a}</p>
          </details>
        ))}
      </div>
    </div>
  );
}
