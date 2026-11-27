import { zodResolver } from "@hookform/resolvers/zod";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { useNavigate } from "react-router-dom";

import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { FieldError, Input, Label } from "@/components/ui/Input";
import { getApiErrorMessage } from "@/lib/apiError";

import { registerUser } from "../api";
import { registerSchema, type RegisterFormValues } from "../schemas";

export function RegisterForm() {
  const navigate = useNavigate();
  const [serverError, setServerError] = useState<string | null>(null);
  const form = useForm<RegisterFormValues>({ resolver: zodResolver(registerSchema) });

  async function onSubmit(values: RegisterFormValues) {
    setServerError(null);
    try {
      await registerUser({
        email: values.email || undefined,
        password: values.password,
        display_name: values.displayName || undefined,
      });
      navigate("/login", { replace: true, state: { justRegistered: true } });
    } catch (err: unknown) {
      setServerError(getApiErrorMessage(err, "Couldn't create your account. Please try again."));
    }
  }

  return (
    <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-4">
      {serverError && <Alert variant="error">{serverError}</Alert>}
      <div>
        <Label htmlFor="displayName">Display name</Label>
        <Input id="displayName" autoComplete="name" {...form.register("displayName")} />
      </div>
      <div>
        <Label htmlFor="email">Email</Label>
        <Input id="email" type="email" autoComplete="email" {...form.register("email")} />
        <FieldError>{form.formState.errors.email?.message}</FieldError>
      </div>
      <div>
        <Label htmlFor="password">Password</Label>
        <Input
          id="password"
          type="password"
          autoComplete="new-password"
          {...form.register("password")}
        />
        <FieldError>{form.formState.errors.password?.message}</FieldError>
      </div>
      <div>
        <Label htmlFor="confirmPassword">Confirm password</Label>
        <Input
          id="confirmPassword"
          type="password"
          autoComplete="new-password"
          {...form.register("confirmPassword")}
        />
        <FieldError>{form.formState.errors.confirmPassword?.message}</FieldError>
      </div>
      <Button type="submit" isLoading={form.formState.isSubmitting} className="w-full">
        Create account
      </Button>
    </form>
  );
}
