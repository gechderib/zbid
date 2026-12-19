import { useEffect } from "react";

import { HomePage } from "@/features/auctions/pages/HomePage";
import { useAuthSheet } from "@/stores/authSheetStore";

/** /register: the feed with the sign-up sheet open. */
export function RegisterPage() {
  const open = useAuthSheet((s) => s.open);
  useEffect(() => {
    open("register");
  }, [open]);
  return <HomePage />;
}
