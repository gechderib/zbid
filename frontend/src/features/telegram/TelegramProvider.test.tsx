import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { TelegramProvider, useTelegram } from "./TelegramProvider";

function Probe() {
  const { isTelegram } = useTelegram();
  return <span>{isTelegram ? "in-telegram" : "in-browser"}</span>;
}

describe("TelegramProvider", () => {
  it("behaves as a normal browser when window.Telegram is absent", () => {
    render(
      <TelegramProvider>
        <Probe />
      </TelegramProvider>,
    );
    expect(screen.getByText("in-browser")).toBeInTheDocument();
  });
});
