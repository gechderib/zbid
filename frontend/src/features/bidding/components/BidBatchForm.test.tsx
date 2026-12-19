import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import type { RuleSnapshot } from "@/features/auctions/types";

import { BidBatchForm } from "./BidBatchForm";

const rules: RuleSnapshot = {
  min_bid: "1.00",
  max_bid: "100.00",
  bid_increment: "0.01",
  bid_precision: 2,
  max_bids_per_user: 3,
  allow_multiple_bids: true,
  allow_bid_edit: false,
  allow_bid_cancel: false,
  no_winner_policy: "LOWEST_OVERALL_BID",
  tie_breaking_policy: "EARLIEST_SUBMISSION",
  fee_refundable_on_no_win: false,
  winner_claim_deadline_hours: 72,
};

function renderForm(
  overrides: Partial<Parameters<typeof BidBatchForm>[0]> = {},
) {
  const queryClient = new QueryClient();
  render(
    <QueryClientProvider client={queryClient}>
      <BidBatchForm
        auctionId="auction-1"
        rules={rules}
        serviceFee="50.00"
        currency="ETB"
        activeBidCount={0}
        {...overrides}
      />
    </QueryClientProvider>,
  );
}

describe("BidBatchForm", () => {
  it("starts with a single bid row", () => {
    renderForm();
    expect(screen.getAllByLabelText(/your bid/i)).toHaveLength(1);
  });

  it("adds another bid row and updates the running total", () => {
    renderForm();
    fireEvent.click(screen.getByText(/bid multiple amounts at once/i));
    expect(screen.getAllByRole("textbox")).toHaveLength(2);
    expect(screen.getByText("100.00 ETB")).toBeInTheDocument();
  });

  it("rejects duplicate amounts across rows on submit", () => {
    renderForm();
    fireEvent.click(screen.getByText(/bid multiple amounts at once/i));
    const inputs = screen.getAllByRole("textbox");
    fireEvent.change(inputs[0], { target: { value: "10" } });
    fireEvent.change(inputs[1], { target: { value: "10" } });
    fireEvent.click(screen.getByRole("button", { name: /pay .* bid/i }));
    expect(screen.getAllByText(/different amount/i).length).toBeGreaterThan(0);
  });

  it("hides the add-another-bid control once the per-person cap is reached", () => {
    renderForm({ activeBidCount: 3 });
    expect(screen.getByText(/you've reached the limit/i)).toBeInTheDocument();
  });
});
