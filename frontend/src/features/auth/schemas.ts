import { z } from "zod";

// The field only ever holds the 9-digit subscriber number — "+251" is a fixed prefix shown
// beside it (PhoneField.tsx), never part of what's typed or validated here. The transform
// prepends it so every consumer of a parsed form value gets the full "251XXXXXXXXX" the API
// expects, without having to remember to do it themselves.
const phoneSchema = z
  .string()
  .trim()
  .regex(/^[79]\d{8}$/, "Enter a 9-digit number starting with 9 or 7")
  .transform((v) => `251${v}`);

const passwordSchema = z
  .string()
  .min(6, "Must be 6-15 characters")
  .max(15, "Must be 6-15 characters");

export const registerSchema = z
  .object({
    phone: phoneSchema,
    password: passwordSchema,
    confirmPassword: z.string(),
  })
  .refine((data) => data.password === data.confirmPassword, {
    message: "Passwords do not match",
    path: ["confirmPassword"],
  });

export type RegisterFormValues = z.infer<typeof registerSchema>;

export const setPasswordSchema = z
  .object({
    password: passwordSchema,
    confirmPassword: z.string(),
  })
  .refine((data) => data.password === data.confirmPassword, {
    message: "Passwords do not match",
    path: ["confirmPassword"],
  });

export type SetPasswordFormValues = z.infer<typeof setPasswordSchema>;

export const loginSchema = z.object({
  phone: phoneSchema,
  password: z.string().min(1, "Password is required"),
});

export type LoginFormValues = z.infer<typeof loginSchema>;

export const mfaCodeSchema = z.object({
  code: z.string().length(6, "Enter the 6-digit code"),
});

export type MfaCodeFormValues = z.infer<typeof mfaCodeSchema>;
