import { Link } from "react-router-dom";

import { AuthShell } from "../components/AuthShell";
import { RegisterForm } from "../components/RegisterForm";

export function RegisterPage() {
  return (
    <AuthShell title="Create your account" subtitle="Join in seconds — no payment required to sign up.">
      <RegisterForm />
      <p className="mt-5 text-center text-sm text-fg-muted">
        Already have an account?{" "}
        <Link to="/login" className="font-semibold text-primary hover:underline">
          Log in
        </Link>
      </p>
    </AuthShell>
  );
}
