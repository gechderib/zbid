import { zodResolver } from "@hookform/resolvers/zod";
import { useState } from "react";
import { useForm } from "react-hook-form";

import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { FieldError, Label, PasswordInput } from "@/components/ui/Input";
import { getApiErrorMessage } from "@/lib/apiError";

import { registerUser } from "../api";
import { registerSchema, type RegisterFormValues } from "../schemas";
import { PhoneField } from "./PhoneField";

export function RegisterForm({ onSuccess }: { onSuccess: () => void }) {
  const [serverError, setServerError] = useState<string | null>(null);
  const form = useForm<RegisterFormValues>({
    resolver: zodResolver(registerSchema),
  });

  async function onSubmit(values: RegisterFormValues) {
    setServerError(null);
    try {
      await registerUser({
        phone: values.phone,
        password: values.password,
      });
      onSuccess();
    } catch (err: unknown) {
      setServerError(
        getApiErrorMessage(
          err,
          "Couldn't create your account. Please try again.",
        ),
      );
    }
  }

  return (
    <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-4">
      {serverError && <Alert variant="error">{serverError}</Alert>}
      <PhoneField
        register={form.register("phone")}
        error={form.formState.errors.phone?.message}
      />
      <div>
        <Label htmlFor="password">Password</Label>
        <PasswordInput
          id="password"
          autoComplete="new-password"
          maxLength={15}
          aria-invalid={Boolean(form.formState.errors.password)}
          {...form.register("password")}
        />
        <FieldError>{form.formState.errors.password?.message}</FieldError>
      </div>
      <div>
        <Label htmlFor="confirmPassword">Confirm password</Label>
        <PasswordInput
          id="confirmPassword"
          autoComplete="new-password"
          maxLength={15}
          aria-invalid={Boolean(form.formState.errors.confirmPassword)}
          {...form.register("confirmPassword")}
        />
        <FieldError>
          {form.formState.errors.confirmPassword?.message}
        </FieldError>
      </div>
      <Button
        type="submit"
        size="lg"
        isLoading={form.formState.isSubmitting}
        className="w-full"
      >
        Create account
      </Button>
    </form>
  );
}
