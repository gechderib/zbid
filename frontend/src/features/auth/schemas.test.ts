import { describe, expect, it } from "vitest";

import { loginSchema, registerSchema } from "./schemas";

describe("registerSchema", () => {
  it("rejects mismatched passwords", () => {
    const result = registerSchema.safeParse({
      email: "a@example.com",
      password: "correct-horse-battery",
      confirmPassword: "different-password",
    });
    expect(result.success).toBe(false);
  });

  it("rejects passwords shorter than 10 characters", () => {
    const result = registerSchema.safeParse({
      email: "a@example.com",
      password: "short1",
      confirmPassword: "short1",
    });
    expect(result.success).toBe(false);
  });

  it("accepts a valid registration", () => {
    const result = registerSchema.safeParse({
      email: "a@example.com",
      password: "correct-horse-battery",
      confirmPassword: "correct-horse-battery",
    });
    expect(result.success).toBe(true);
  });
});

describe("loginSchema", () => {
  it("requires a valid email", () => {
    const result = loginSchema.safeParse({ email: "not-an-email", password: "x" });
    expect(result.success).toBe(false);
  });
});
