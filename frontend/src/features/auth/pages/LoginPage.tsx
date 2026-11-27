import { Link, useLocation } from "react-router-dom";

import { Alert } from "@/components/ui/Alert";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/Card";

import { LoginForm } from "../components/LoginForm";

export function LoginPage() {
  const location = useLocation();
  const justRegistered = Boolean((location.state as { justRegistered?: boolean } | null)?.justRegistered);

  return (
    <div className="mx-auto max-w-sm space-y-4">
      {justRegistered && (
        <Alert variant="success">Account created — log in to continue.</Alert>
      )}
      <Card>
        <CardHeader>
          <CardTitle>Log in to zbid</CardTitle>
        </CardHeader>
        <CardContent>
          <LoginForm />
          <p className="mt-4 text-center text-sm text-slate-500">
            New here?{" "}
            <Link to="/register" className="font-medium text-brand-700 hover:underline">
              Create an account
            </Link>
          </p>
        </CardContent>
      </Card>
    </div>
  );
}
