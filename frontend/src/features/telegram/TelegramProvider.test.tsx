import { render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";

import { TelegramProvider, useTelegram } from "./TelegramProvider";

function Probe() {
  const { isTelegram } = useTelegram();
  return <span>{isTelegram ? "in-telegram" : "in-browser"}</span>;
}

describe("TelegramProvider", () => {
  afterEach(() => {
    delete window.Telegram;
  });

  it("behaves as a normal browser when window.Telegram is absent", () => {
    render(
      <TelegramProvider>
        <Probe />
      </TelegramProvider>,
    );
    expect(screen.getByText("in-browser")).toBeInTheDocument();
  });

  it("behaves as a normal browser when telegram-web-app.js loaded but initData is empty", () => {
    // Real bug: telegram-web-app.js is loaded on every page (index.html), even a plain
    // browser visit outside Telegram — it still defines `window.Telegram.WebApp`, just with
    // an empty `initData`. Treating mere object presence as "in Telegram" hid the whole
    // header (and every nav link above the mobile breakpoint) for every ordinary visitor.
    window.Telegram = {
      WebApp: {
        initData: "",
        initDataUnsafe: {},
        colorScheme: "light",
        themeParams: {},
        viewportHeight: 0,
        viewportStableHeight: 0,
        isExpanded: false,
        ready: () => {},
        expand: () => {},
        close: () => {},
        BackButton: {
          isVisible: false,
          show: () => {},
          hide: () => {},
          onClick: () => {},
          offClick: () => {},
        },
        onEvent: () => {},
        offEvent: () => {},
      },
    };

    render(
      <TelegramProvider>
        <Probe />
      </TelegramProvider>,
    );
    expect(screen.getByText("in-browser")).toBeInTheDocument();
  });

  it("detects Telegram only once initData is actually populated", () => {
    window.Telegram = {
      WebApp: {
        initData: "query_id=abc&user=%7B%7D&hash=deadbeef",
        initDataUnsafe: {},
        colorScheme: "light",
        themeParams: {},
        viewportHeight: 0,
        viewportStableHeight: 0,
        isExpanded: false,
        ready: () => {},
        expand: () => {},
        close: () => {},
        BackButton: {
          isVisible: false,
          show: () => {},
          hide: () => {},
          onClick: () => {},
          offClick: () => {},
        },
        onEvent: () => {},
        offEvent: () => {},
      },
    };

    render(
      <TelegramProvider>
        <Probe />
      </TelegramProvider>,
    );
    expect(screen.getByText("in-telegram")).toBeInTheDocument();
  });
});
