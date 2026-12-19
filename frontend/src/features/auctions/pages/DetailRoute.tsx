import { useCallback, useState } from "react";
import type { ComponentType } from "react";
import { useLocation, useNavigate } from "react-router-dom";

import { MyBidsPage } from "@/features/bidding/pages/MyBidsPage";

import { AuctionDetailPage } from "./AuctionDetailPage";
import { AuctionsPage } from "./AuctionsPage";
import { HomePage } from "./HomePage";

/** The screens a draw can be opened from; the draw is pushed over the one you came from. */
const BACKGROUNDS: Record<string, ComponentType> = {
  "/": HomePage,
  "/draws": AuctionsPage,
  "/me/bids": MyBidsPage,
};

/**
 * /draws/:id as a pushed screen: the page you came from stays on screen underneath (drifting
 * left), the draw slides in from the right, and Back slides it out again before the route
 * changes. Opened directly by link, the feed sits underneath.
 */
export function DetailRoute() {
  const location = useLocation();
  const navigate = useNavigate();
  const from = (location.state as { from?: string } | null)?.from;
  const Background = BACKGROUNDS[from ?? "/"] ?? HomePage;
  const [closing, setClosing] = useState(false);

  const back = useCallback(() => setClosing(true), []);
  const leave = useCallback(() => {
    if (from) navigate(-1);
    else navigate("/", { replace: true });
  }, [from, navigate]);

  return (
    <>
      <div
        className={`[&_.animate-item-in]:!animate-none ${closing ? "animate-under-pop" : "animate-under-push"}`}
        aria-hidden="true"
        // React 18 has no `inert` prop type; this keeps the page underneath out of focus order.
        {...({ inert: "" } as object)}
      >
        <Background />
      </div>
      <AuctionDetailPage closing={closing} onBack={back} onClosed={leave} />
    </>
  );
}
