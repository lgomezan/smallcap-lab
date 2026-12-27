import { expect, it } from "vitest";
import { describeUserAgent, formatDateTime, weeklyTimeLabel } from "./labels";

it("formats weekly time", () => {
  expect(weeklyTimeLabel(30)).toBe("30 min a la semana");
  expect(weeklyTimeLabel(60)).toBe("1 h a la semana");
  expect(weeklyTimeLabel(90)).toBe("1 h 30 min a la semana");
});

it("shows UTC explicitly", () => {
  expect(formatDateTime("2026-01-02T23:30:00Z")).toMatch(/2 ene 2026.*23:30 UTC/);
});

it("names browsers without guessing", () => {
  const edge = "Mozilla/5.0 (Windows NT 10.0) Chrome/140.0 Safari/537.36 Edg/140.0";
  expect(describeUserAgent(edge)).toBe("Edge en Windows");
  expect(describeUserAgent("")).toBe("Navegador desconocido");
});
