import { z } from "zod";

export const registerSchema = z
  .object({
    email: z.string().email("Enter a valid email").optional().or(z.literal("")),
    password: z.string().min(10, "Must be at least 10 characters"),
    confirmPassword: z.string(),
    displayName: z.string().max(100).optional().or(z.literal("")),
  })
  .refine((data) => data.password === data.confirmPassword, {
    message: "Passwords do not match",
    path: ["confirmPassword"],
  });

export type RegisterFormValues = z.infer<typeof registerSchema>;

export const loginSchema = z.object({
  email: z.string().email("Enter a valid email"),
  password: z.string().min(1, "Password is required"),
});

export type LoginFormValues = z.infer<typeof loginSchema>;

export const mfaCodeSchema = z.object({
  code: z.string().length(6, "Enter the 6-digit code"),
});

export type MfaCodeFormValues = z.infer<typeof mfaCodeSchema>;
