import { render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { CountdownTimer } from "./CountdownTimer";

const NOW = new Date("2026-12-19T12:00:00Z").getTime();
const at = (ms: number) => new Date(NOW + ms).toISOString();
const MIN = 60_000;
const HOUR = 60 * MIN;

describe("CountdownTimer", () => {
  beforeEach(() => {
    vi.useFakeTimers();
    vi.setSystemTime(NOW);
  });
  afterEach(() => vi.useRealTimers());

  it("always shows days, hours, minutes and seconds", () => {
    render(<CountdownTimer target={at(42 * MIN + 18_000)} />);
    expect(screen.getByText("00d 00h 42m 18s")).toBeInTheDocument();
  });

  it.each([
    ["calm", 2 * 24 * HOUR, "text-fg", "bg-accent-warm/10"],
    ["warm", 5 * HOUR, "text-accent-warm", "bg-accent-warm/10"],
  ])("%s stage is plain text", (_, ms, has, hasNot) => {
    const { container } = render(<CountdownTimer target={at(ms)} />);
    const el = container.firstElementChild!;
    expect(el.className).toContain(has);
    expect(el.className).not.toContain(hasNot);
  });

  it("under an hour becomes a warm pill", () => {
    const { container } = render(<CountdownTimer target={at(42 * MIN)} />);
    expect(container.firstElementChild!.className).toContain("bg-accent-warm/10");
    expect(container.firstElementChild!.className).not.toContain("ring-1");
  });

  it("final five minutes adds an edge and announces once", () => {
    const { container } = render(<CountdownTimer target={at(4 * MIN)} />);
    expect(container.firstElementChild!.className).toContain("ring-1");
    expect(screen.getByText("Less than 5 minutes left")).toBeInTheDocument();
  });

  it("urgent lifts a calm timer to warm", () => {
    const { container } = render(<CountdownTimer target={at(3 * 24 * HOUR)} urgent />);
    expect(container.firstElementChild!.className).toContain("text-accent-warm");
  });

  it("shows Closed after the end", () => {
    render(<CountdownTimer target={at(-1000)} />);
    expect(screen.getByText("Closed")).toBeInTheDocument();
  });
});
