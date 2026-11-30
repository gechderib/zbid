import { Link, useLocation } from "react-router-dom";

import { Alert } from "@/components/ui/Alert";

import { AuthShell } from "../components/AuthShell";
import { LoginForm } from "../components/LoginForm";

export function LoginPage() {
  const location = useLocation();
  const justRegistered = Boolean((location.state as { justRegistered?: boolean } | null)?.justRegistered);

  return (
    <AuthShell title="Welcome back" subtitle="Log in to join auctions and track your bids.">
      {justRegistered && (
        <Alert variant="success" className="mb-4">
          Account created — log in to continue.
        </Alert>
      )}
      <LoginForm />
      <p className="mt-5 text-center text-sm text-ink-500">
        New here?{" "}
        <Link to="/register" className="font-semibold text-brand-700 hover:underline">
          Create an account
        </Link>
      </p>
    </AuthShell>
  );
}
