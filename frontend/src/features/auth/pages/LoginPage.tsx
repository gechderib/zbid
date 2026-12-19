import { useEffect } from "react";
import { useLocation } from "react-router-dom";

import { HomePage } from "@/features/auctions/pages/HomePage";
import { useAuthSheet } from "@/stores/authSheetStore";

/** /login is an entry point (deep links, protected routes): the feed with the log-in sheet open. */
export function LoginPage() {
  const location = useLocation();
  const open = useAuthSheet((s) => s.open);

  useEffect(() => {
    const from = (
      location.state as { from?: string | { pathname: string } } | null
    )?.from;
    const returnTo = typeof from === "string" ? from : from?.pathname;
    open("login", { returnTo });
  }, [location.state, open]);

  return <HomePage />;
}
