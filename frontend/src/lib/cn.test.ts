import { describe, expect, it } from "vitest";

import { cn, TYPE_SCALE } from "./cn";

describe("cn", () => {
  it("keeps a type-scale size next to a text color", () => {
    for (const size of TYPE_SCALE) {
      expect(cn(`text-${size}`, "text-fg")).toBe(`text-${size} text-fg`);
    }
    expect(cn("text-button", "text-primary-on")).toBe(
      "text-button text-primary-on",
    );
  });

  it("still lets a later size or color override an earlier one", () => {
    expect(cn("text-body", "text-label")).toBe("text-label");
    expect(cn("text-fg", "text-accent-warm")).toBe("text-accent-warm");
  });

  it("merges ordinary conflicts as before", () => {
    expect(cn("px-2", "px-4")).toBe("px-4");
  });
});
