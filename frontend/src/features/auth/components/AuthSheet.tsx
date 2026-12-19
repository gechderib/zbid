import { useState } from "react";
import { useLocation, useNavigate } from "react-router-dom";

import { Alert } from "@/components/ui/Alert";
import { Sheet } from "@/components/ui/Sheet";
import { useAuthSheet } from "@/stores/authSheetStore";

import { LoginForm } from "./LoginForm";
import { RegisterForm } from "./RegisterForm";

function SwitchLine({
  question,
  action,
  onClick,
}: {
  question: string;
  action: string;
  onClick: () => void;
}) {
  return (
    <p className="mt-4 text-center text-body text-fg-muted">
      {question}{" "}
      <button
        type="button"
        onClick={onClick}
        className="font-semibold text-primary hover:underline"
      >
        {action}
      </button>
    </p>
  );
}

/** Log in and sign up as one bottom sheet, mounted once in the main layout. */
export function AuthSheet() {
  const { mode, notice, returnTo, open, close } = useAuthSheet();
  const navigate = useNavigate();
  const { pathname } = useLocation();
  // The sheet keeps its content while it slides away: `mode` is already null by then.
  const [lastMode, setLastMode] = useState<"login" | "register">("login");
  if (mode !== null && mode !== lastMode) setLastMode(mode);
  const shownMode = mode ?? lastMode;
  const onAuthRoute = pathname === "/login" || pathname === "/register";

  function dismiss() {
    close();
    // /login and /register are only entry points that open this sheet over the feed.
    if (onAuthRoute) navigate("/", { replace: true });
  }

  function loggedIn() {
    const target = returnTo;
    close();
    if (target) navigate(target, { replace: true });
    else if (onAuthRoute) navigate("/", { replace: true });
  }

  return (
    <Sheet
      open={mode !== null}
      onOpenChange={(o) => {
        if (!o) dismiss();
      }}
      title={shownMode === "register" ? "Create account" : "Log in"}
      description={
        shownMode === "register"
          ? "Sign up with your phone number."
          : "Log in to bid and track your draws."
      }
    >
      {notice && (
        <Alert variant="success" className="mb-4">
          {notice}
        </Alert>
      )}
      {shownMode === "register" ? (
        <>
          <RegisterForm
            onSuccess={() =>
              open("login", { notice: "Account created. Log in to continue." })
            }
          />
          <SwitchLine
            question="Have an account?"
            action="Log in"
            onClick={() => open("login")}
          />
          <p className="mt-3.5 text-center text-caption text-fg-muted">
            By continuing you agree to our{" "}
            <a href="/terms" className="underline">
              Terms
            </a>{" "}
            and{" "}
            <a href="/privacy" className="underline">
              Privacy policy
            </a>
            .
          </p>
        </>
      ) : (
        <>
          <LoginForm onSuccess={loggedIn} />
          <SwitchLine
            question="New here?"
            action="Create an account"
            onClick={() => open("register")}
          />
        </>
      )}
    </Sheet>
  );
}
