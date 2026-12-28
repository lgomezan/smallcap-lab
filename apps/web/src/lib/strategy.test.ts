import { describe, expect, it } from "vitest";
import type { StrategyDefinition } from "./api/types";
import { EMPTY, exact, locate, newCondition, readRules, split, toDefinition } from "./strategy";

const DEFINITION: StrategyDefinition = {
  schema_version: "1.0",
  bar: "1d",
  decided: "after_close",
  metadata: { title: "T", hypothesis: "H", refuted_if: "R" },
  universe: {
    exchanges: ["NASDAQ"],
    instrument_types: ["common_stock"],
    minimum_close: "2",
    market_cap: { minimum: "50000000", maximum: null },
    liquidity: { minimum_dollar_volume: "2000000", sessions: 20 },
  },
  entry: {
    all: [
      {
        left: { kind: "bar", field: "volume", sessions_ago: 0 },
        op: "gte",
        right: {
          kind: "rolling",
          summary: "mean",
          field: "volume",
          sessions: 20,
          includes_today: false,
          times: "2.5",
        },
      },
      {
        left: { kind: "change", sessions: 5 },
        op: "lte",
        right: { kind: "number", value: "-0.075" },
      },
    ],
    fill: "next_open",
    without_price: "cancel",
  },
  exit: {
    any: [],
    max_sessions: 15,
    fill: "next_open",
    without_price: "retry_next_session",
    delisting: "announced_amount_or_stop",
  },
  sizing: {
    initial_cash: "10000",
    position_fraction: "0.1",
    risk: { fraction: "0.005", atr_sessions: 14, atr_times: "2" },
  },
  portfolio: {
    max_positions: 3,
    volume_fraction: "0.01",
    volume_sessions: 20,
    priority: "dollar_volume",
    short_selling: false,
    margin: false,
  },
  costs: {
    commission_per_order: "0",
    slippage_bps_optimistic: "0",
    slippage_bps_base: "12.5",
    slippage_bps_stress: "100",
  },
  validation: {
    snapshot_id: "x",
    start: "2021-01-04",
    in_sample_end: "2021-12-31",
    out_of_sample_start: "2022-01-03",
    end: "2022-12-30",
  },
};

describe("strategy form", () => {
  it("reads a definition and gives back the same one", () => {
    expect(toDefinition(readRules(DEFINITION))).toEqual(DEFINITION);
  });

  it("shows percentages as they are written", () => {
    const form = readRules(DEFINITION);
    expect([
      form.position,
      form.risk,
      form.volume,
      form.base,
      form.stress,
      form.optimistic,
    ]).toEqual(["10", "0.5", "1", "0.125", "1", "0"]);
    expect(form.entry[1]?.right.value).toBe("-7.5");
  });

  it("starts with the careful assumption, and keeps the one of a saved strategy", () => {
    const start = toDefinition(EMPTY) as { exit: object };
    expect(start.exit).toMatchObject({ delisting: "announced_amount_or_nothing" });
    expect(readRules(DEFINITION).delisting).toBe("announced_amount_or_stop");
    expect(locate("exit.delisting")).toEqual({ step: "exit", label: "Si la excluyen de bolsa" });
  });

  it("leaves what is not decided empty", () => {
    const text = JSON.stringify(toDefinition({ ...EMPTY, entry: [newCondition()] }));
    expect(text).toContain('"max_sessions":null');
    expect(text).toContain('"all":[{"left":{},"op":"","right":{}}]');
  });

  it("does not guess includes_today", () => {
    const rule = newCondition();
    const right = { ...rule.right, kind: "rolling" as const };
    const made = toDefinition({ ...EMPTY, entry: [{ ...rule, right }] });
    expect(JSON.stringify(made)).toContain('"includes_today":null');
  });

  it("accepts the decimal comma", () => {
    expect(exact(" 2,5 ")).toBe("2.5");
    expect(exact("  ")).toBeNull();
    const made = toDefinition({ ...EMPTY, position: "12,5" }) as { sizing: object };
    expect(made.sizing).toMatchObject({ position_fraction: "0.125" });
  });

  it("says where each problem is", () => {
    expect(locate("entry.all.1.right.rolling.sessions")).toEqual({
      step: "entry",
      label: "Condición 2",
    });
    expect(locate("portfolio.max_positions")).toEqual({
      step: "sizing",
      label: "Posiciones a la vez",
    });
    expect(locate("validation")).toEqual({ step: "validation", label: "Periodo" });
  });

  it("splits the dates in order", () => {
    expect(split("2021-01-01", "2021-01-11")).toEqual({
      start: "2021-01-01",
      inSampleEnd: "2021-01-08",
      outOfSampleStart: "2021-01-09",
      end: "2021-01-11",
    });
  });
});
