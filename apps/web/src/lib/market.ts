/** Addresses, dates and geometry of the historical market. Pure functions. */
import type { Bars, MarketAction, PriceBasis } from "./api/types";
import { describeAction } from "./labels";

export const PERIODS = { "3m": 3, "6m": 6, "1a": 12, "2a": 24 } as const;
export type Period = keyof typeof PERIODS;
export const PERIOD_LABELS: Record<Period, string> = {
  "3m": "3 meses",
  "6m": "6 meses",
  "1a": "1 año",
  "2a": "2 años",
};

type Params = Record<string, string | string[] | undefined>;

export function textParam(params: Params, name: string): string {
  const value = params[name];
  return typeof value === "string" ? value.trim() : "";
}

export const readPeriod = (params: Params): Period => {
  const value = textParam(params, "periodo");
  return value in PERIODS ? (value as Period) : "6m";
};

export const readBasis = (params: Params): PriceBasis =>
  textParam(params, "precio") === "ajustado" ? "split_adjusted" : "raw";

export function isDay(value: string): boolean {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(value)) return false;
  const parsed = new Date(`${value}T00:00:00Z`);
  return !Number.isNaN(parsed.getTime()) && parsed.toISOString().startsWith(value);
}

/** The day asked for, brought inside the data. ISO days sort like text. */
export function chooseDay(asked: string, first: string, last: string) {
  if (!asked) return { day: last, moved: false };
  if (!isDay(asked)) return { day: last, moved: true };
  const day = asked < first ? first : asked > last ? last : asked;
  return { day, moved: day !== asked };
}

export function monthsBefore(day: string, months: number): string {
  const start = new Date(`${day}T00:00:00Z`);
  start.setUTCMonth(start.getUTCMonth() - months);
  return start.toISOString().slice(0, 10);
}

export type Query = Record<string, string | string[] | undefined>;

/** Every link inside the market keeps the date: losing it would show another moment. */
export function marketHref(path: string, params: Query): string {
  const query = new URLSearchParams();
  for (const [name, value] of Object.entries(params))
    for (const one of [value].flat()) if (one) query.append(name, one);
  return query.size ? `${path}?${query}` : path;
}

export type Candle = {
  day: string;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
};
export type Gap = Bars["absences"][number];
export type Slot = ({ candle: Candle } | { gap: Gap }) & { start: number; size: number };

/** One place per session, those without a price too, so that a gap in the data is seen. */
export function layout(bars: Bars["bars"], absences: Gap[]): { slots: Slot[]; total: number } {
  const pieces = [
    ...bars.map((bar) => ({
      day: bar.session_date,
      size: 1,
      candle: {
        day: bar.session_date,
        open: Number(bar.open),
        high: Number(bar.high),
        low: Number(bar.low),
        close: Number(bar.close),
        volume: bar.volume,
      },
    })),
    ...absences
      .filter((gap) => gap.reason !== "not_listed" && gap.reason !== "delisted")
      .map((gap) => ({ day: gap.first_session, size: gap.sessions, gap })),
  ].sort((a, b) => a.day.localeCompare(b.day));
  let total = 0;
  const slots = pieces.map((piece): Slot => {
    const start = total;
    total += piece.size;
    return "candle" in piece
      ? { candle: piece.candle, start, size: 1 }
      : { gap: piece.gap, start, size: piece.size };
  });
  return { slots, total };
}

/** Round values inside the range: 1, 2 or 5 times a power of ten. */
export function ticks(low: number, high: number, wanted = 4): number[] {
  const rough = (high - low) / wanted;
  if (!(rough > 0)) return [low];
  const power = 10 ** Math.floor(Math.log10(rough));
  const step = [1, 2, 5, 10].map((n) => n * power).find((n) => n >= rough) ?? 10 * power;
  const found: number[] = [];
  for (let n = Math.ceil(low / step); n * step <= high; n++)
    found.push(Number((n * step).toFixed(8)));
  return found;
}

/** Null when it would compare different things: a missing session or a split in between. */
export function dayChange(slots: Slot[], index: number, splitDays: string[]): number | null {
  const now = slots[index];
  const before = slots[index - 1];
  if (!now || !before || !("candle" in now) || !("candle" in before)) return null;
  if (splitDays.includes(now.candle.day)) return null;
  return now.candle.close / before.candle.close - 1;
}

/** The day in New York of a moment. */
export const marketDay = (iso: string): string =>
  new Intl.DateTimeFormat("sv-SE", { timeZone: "America/New_York" }).format(new Date(iso));

/** Splits to point out: only those with prices before them on the chart. */
export const splitMarks = (actions: MarketAction[], bars: Bars["bars"]) =>
  actions
    .filter((a) => a.action_type === "split" && bars.some((b) => b.session_date < a.effective_on))
    .map((a) => ({ day: a.effective_on, label: describeAction(a) }));
