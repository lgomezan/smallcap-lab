import { describe, expect, it } from "vitest";
import {
  adjustedCloses,
  BARS,
  dilution,
  gainToRecover,
  marketBuy,
  ORDER_BOOK,
  positionSize,
  relativeVolume,
  REVERSE_SPLIT,
} from "./figures";

// Every expected number below is one that a lesson prints in its text.

describe("libro de órdenes", () => {
  it.each([
    [300, 4.05],
    [700, 4.0786],
    [1000, 4.115],
  ])("%i acciones a mercado", (shares, average) => {
    expect(marketBuy(ORDER_BOOK.asks, shares).average).toBeCloseTo(average, 4);
  });
  it("calcula coste y deslizamiento", () => {
    const result = marketBuy(ORDER_BOOK.asks, 1000);
    expect(result.cost).toBeCloseTo(4115);
    expect(result.slippage).toBeCloseTo(0.016, 3);
  });
});

it("dilución: el ejercicio de la lección", () => {
  const result = dilution(40e6, 24e6, 4000);
  expect(result.stakeBefore).toBeCloseTo(0.0001);
  expect(result.stakeAfter).toBeCloseTo(0.0000625);
  expect(result.lost).toBeCloseTo(0.375);
});

it.each([
  [0.1, 0.111],
  [0.25, 0.333],
  [0.5, 1],
  [0.75, 3],
  [0.9, 9],
])("recuperar una pérdida de %d", (loss, gain) => {
  expect(gainToRecover(loss)).toBeCloseTo(gain, 3);
});

describe("tamaño de posición", () => {
  const plan = { account: 10_000, riskPercent: 1, entry: 5, stop: 4.5, open: 3.6 };
  it("ejemplo, error frecuente y ejercicio de la lección", () => {
    const example = positionSize(plan)!;
    expect(example.shares).toBe(200);
    expect(example.planned).toBeCloseTo(100);
    expect(example.actual).toBeCloseTo(280);
    const mistake = positionSize({ ...plan, stop: 4.9 })!;
    expect(mistake.shares).toBe(1000);
    expect(mistake.actual).toBeCloseTo(1400);
    const exercise = positionSize({
      account: 6000,
      riskPercent: 1,
      entry: 3,
      stop: 2.7,
      open: 2.1,
    })!;
    expect(exercise.shares).toBe(200);
    expect(exercise.actual).toBeCloseTo(180);
  });
  it("nunca supera el dinero disponible", () => {
    const result = positionSize({ ...plan, stop: 4.99 })!;
    expect(result).toMatchObject({ shares: 2000, capped: true, invested: 10_000 });
  });
  it("una apertura por encima del stop no mejora la salida prevista", () => {
    const result = positionSize({ ...plan, open: 6 })!;
    expect(result.actual).toBe(result.planned);
  });
  it.each([{ stop: 5 }, { stop: 0 }, { account: NaN }, { entry: -1 }])(
    "rechaza datos sin sentido %o",
    (change) => expect(positionSize({ ...plan, ...change })).toBeNull(),
  );
});

describe("velas sintéticas", () => {
  it("son coherentes", () => {
    for (const { open, high, low, close } of BARS) {
      expect(high).toBeGreaterThanOrEqual(Math.max(open, close));
      expect(low).toBeLessThanOrEqual(Math.min(open, close));
    }
  });
  it("cumplen la solución del ejercicio", () => {
    const range = BARS.slice(0, 10);
    expect(Math.min(...range.map((b) => b.low))).toBe(4.7);
    expect(Math.max(...range.map((b) => b.high))).toBe(5.25);
    expect(BARS[12]).toMatchObject({ open: 5.3, close: 5.95, volume: 940_000 });
    expect(BARS[12]!.close).toBeGreaterThan(Math.max(...BARS.slice(2, 12).map((b) => b.high)));
    expect(relativeVolume(BARS, 12)).toBeGreaterThan(3);
    expect(relativeVolume(BARS, 9)).toBeNull();
  });
});

it("el ajuste elimina el escalón del reverse split", () => {
  const adjusted = adjustedCloses(REVERSE_SPLIT);
  expect(REVERSE_SPLIT.closes[10]! / REVERSE_SPLIT.closes[9]! - 1).toBeCloseTo(9);
  expect(adjusted[9]).toBeCloseTo(5);
  expect(adjusted.slice(10)).toEqual(REVERSE_SPLIT.closes.slice(10));
});
