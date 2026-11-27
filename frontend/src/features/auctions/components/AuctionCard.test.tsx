import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it } from "vitest";

import type { AuctionListItem } from "../types";
import { AuctionCard } from "./AuctionCard";

function makeAuction(overrides: Partial<AuctionListItem> = {}): AuctionListItem {
  return {
    id: "auction-1",
    slug: "test-prize",
    title: "Test Prize",
    status: "OPEN",
    participation_fee: "0",
    currency: "ETB",
    prize_estimated_value: null,
    opens_at: new Date(Date.now() - 1000).toISOString(),
    closes_at: new Date(Date.now() + 60_000).toISOString(),
    ...overrides,
  };
}

function renderCard(auction: AuctionListItem) {
  return render(
    <MemoryRouter>
      <AuctionCard auction={auction} />
    </MemoryRouter>,
  );
}

describe("AuctionCard", () => {
  it("shows Free for a zero-fee auction", () => {
    renderCard(makeAuction({ participation_fee: "0" }));
    expect(screen.getByText("Free")).toBeInTheDocument();
  });

  it("shows the fee and currency for a paid auction", () => {
    renderCard(makeAuction({ participation_fee: "50.00", currency: "ETB" }));
    expect(screen.getByText("50.00 ETB")).toBeInTheDocument();
  });

  it("renders the auction title and status", () => {
    renderCard(makeAuction({ title: "Brand New Car", status: "OPEN" }));
    expect(screen.getByText("Brand New Car")).toBeInTheDocument();
    expect(screen.getByText("Open")).toBeInTheDocument();
  });
});
