import { zodResolver } from "@hookform/resolvers/zod";
import { useState } from "react";
import { useForm } from "react-hook-form";

import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { FieldError, Input, Label, PasswordInput } from "@/components/ui/Input";
import { setAccessToken } from "@/lib/apiClient";
import { useAuthStore } from "@/stores/authStore";

import { login, verifyMfa } from "../api";
import {
  loginSchema,
  mfaCodeSchema,
  type LoginFormValues,
  type MfaCodeFormValues,
} from "../schemas";
import { isMfaRequired } from "../types";
import { PhoneField } from "./PhoneField";

export function LoginForm({ onSuccess }: { onSuccess: () => void }) {
  const setUser = useAuthStore((s) => s.setUser);
  const [mfaToken, setMfaToken] = useState<string | null>(null);
  const [serverError, setServerError] = useState<string | null>(null);

  const credentialsForm = useForm<LoginFormValues>({
    resolver: zodResolver(loginSchema),
  });
  const mfaForm = useForm<MfaCodeFormValues>({
    resolver: zodResolver(mfaCodeSchema),
  });

  async function onSubmitCredentials(values: LoginFormValues) {
    setServerError(null);
    try {
      const result = await login({
        phone: values.phone,
        password: values.password,
      });
      if (isMfaRequired(result)) {
        setMfaToken(result.mfa_token);
        return;
      }
      setAccessToken(result.access_token);
      setUser(result.user);
      onSuccess();
    } catch {
      setServerError("Invalid phone number or password.");
    }
  }

  async function onSubmitMfa(values: MfaCodeFormValues) {
    if (!mfaToken) return;
    setServerError(null);
    try {
      const result = await verifyMfa({
        mfa_token: mfaToken,
        code: values.code,
      });
      setAccessToken(result.access_token);
      setUser(result.user);
      onSuccess();
    } catch {
      setServerError("That code didn't work. Please try again.");
    }
  }

  if (mfaToken) {
    return (
      <form onSubmit={mfaForm.handleSubmit(onSubmitMfa)} className="space-y-4">
        <p className="text-sm text-fg">
          Enter the 6-digit code from your authenticator app.
        </p>
        {serverError && <Alert variant="error">{serverError}</Alert>}
        <div>
          <Label htmlFor="code">Authentication code</Label>
          <Input
            id="code"
            inputMode="numeric"
            autoComplete="one-time-code"
            maxLength={6}
            {...mfaForm.register("code")}
          />
          <FieldError>{mfaForm.formState.errors.code?.message}</FieldError>
        </div>
        <Button
          type="submit"
          isLoading={mfaForm.formState.isSubmitting}
          className="w-full"
        >
          Verify
        </Button>
      </form>
    );
  }

  return (
    <form
      onSubmit={credentialsForm.handleSubmit(onSubmitCredentials)}
      className="space-y-4"
    >
      {serverError && <Alert variant="error">{serverError}</Alert>}
      <PhoneField
        register={credentialsForm.register("phone")}
        error={credentialsForm.formState.errors.phone?.message}
        invalid={Boolean(serverError)}
      />
      <div>
        <Label htmlFor="password">Password</Label>
        <PasswordInput
          id="password"
          autoComplete="current-password"
          maxLength={15}
          aria-invalid={
            Boolean(credentialsForm.formState.errors.password) ||
            Boolean(serverError)
          }
          {...credentialsForm.register("password")}
        />
        <FieldError>
          {credentialsForm.formState.errors.password?.message}
        </FieldError>
      </div>
      <Button
        type="submit"
        size="lg"
        isLoading={credentialsForm.formState.isSubmitting}
        className="w-full"
      >
        Log in
      </Button>
    </form>
  );
}
