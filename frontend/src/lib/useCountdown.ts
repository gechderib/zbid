import { useEffect, useState } from "react";

const HOUR = 3_600_000;

export type TimerStage = "calm" | "warm" | "hot" | "final";

/** Urgency builds in four steps as the end gets closer. The format never changes. */
export function timerStage(msLeft: number): TimerStage {
  if (msLeft < 5 * 60_000) return "final";
  if (msLeft < HOUR) return "hot";
  if (msLeft < 24 * HOUR) return "warm";
  return "calm";
}

export interface Countdown {
  ended: boolean;
  days: number;
  hours: number;
  minutes: number;
  seconds: number;
  stage: TimerStage;
}

/** Ticks once a second. Cosmetic only: the backend `status` decides auction state. */
export function useCountdown(target: string): Countdown {
  const [now, setNow] = useState(() => Date.now());

  useEffect(() => {
    const id = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(id);
  }, []);

  const diffMs = new Date(target).getTime() - now;
  if (diffMs <= 0) {
    return {
      ended: true,
      days: 0,
      hours: 0,
      minutes: 0,
      seconds: 0,
      stage: "calm",
    };
  }
  const total = Math.floor(diffMs / 1000);
  return {
    ended: false,
    days: Math.floor(total / 86400),
    hours: Math.floor((total % 86400) / 3600),
    minutes: Math.floor((total % 3600) / 60),
    seconds: total % 60,
    stage: timerStage(diffMs),
  };
}
