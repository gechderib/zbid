import { describe, expect, it } from "vitest";

import { loginSchema, registerSchema, setPasswordSchema } from "./schemas";

describe("registerSchema", () => {
  it("rejects mismatched passwords", () => {
    const result = registerSchema.safeParse({
      phone: "911223344",
      password: "pass12",
      confirmPassword: "pass13",
    });
    expect(result.success).toBe(false);
  });

  it("rejects passwords shorter than 6 characters", () => {
    const result = registerSchema.safeParse({
      phone: "911223344",
      password: "abc12",
      confirmPassword: "abc12",
    });
    expect(result.success).toBe(false);
  });

  it("rejects passwords longer than 15 characters", () => {
    const result = registerSchema.safeParse({
      phone: "911223344",
      password: "waytoolongpassword",
      confirmPassword: "waytoolongpassword",
    });
    expect(result.success).toBe(false);
  });

  it("accepts a password within the 6-15 character range", () => {
    const result = registerSchema.safeParse({
      phone: "911223344",
      password: "toolong1",
      confirmPassword: "toolong1",
    });
    expect(result.success).toBe(true);
  });

  it("rejects a phone number that isn't 9 digits starting with 9 or 7", () => {
    const result = registerSchema.safeParse({
      phone: "811223344",
      password: "pass12",
      confirmPassword: "pass12",
    });
    expect(result.success).toBe(false);
  });

  it("accepts a valid registration and prepends the 251 country code", () => {
    const result = registerSchema.safeParse({
      phone: "911223344",
      password: "pass12",
      confirmPassword: "pass12",
    });
    expect(result.success).toBe(true);
    if (result.success) {
      expect(result.data.phone).toBe("251911223344");
    }
  });

  it("also accepts a 7-prefixed number", () => {
    const result = registerSchema.safeParse({
      phone: "711223344",
      password: "pass12",
      confirmPassword: "pass12",
    });
    expect(result.success).toBe(true);
  });
});

describe("loginSchema", () => {
  it("requires a valid phone number", () => {
    const result = loginSchema.safeParse({ phone: "x", password: "x" });
    expect(result.success).toBe(false);
  });

  it("accepts a valid phone number and password", () => {
    const result = loginSchema.safeParse({ phone: "911223344", password: "x" });
    expect(result.success).toBe(true);
  });
});

describe("setPasswordSchema", () => {
  it("rejects mismatched passwords", () => {
    const result = setPasswordSchema.safeParse({
      password: "pass12",
      confirmPassword: "pass13",
    });
    expect(result.success).toBe(false);
  });

  it("accepts a matching 6-15 character password", () => {
    const result = setPasswordSchema.safeParse({
      password: "pass12",
      confirmPassword: "pass12",
    });
    expect(result.success).toBe(true);
  });
});
