import { describe, expect, it } from "vitest";
import { chooseDay, dayChange, isDay, layout, marketHref, monthsBefore, ticks } from "./market";

const bar = (session_date: string, close: string) => ({
  session_date,
  open: "1.0000",
  high: "2.0000",
  low: "0.5000",
  close,
  volume: 10,
});

describe("fechas", () => {
  it("solo acepta días que existen", () => {
    expect(["2022-03-15", "2024-02-29"].every(isDay)).toBe(true);
    expect(["2022-02-30", "15/03/2022", "", "2022-3-1", "x"].some(isDay)).toBe(false);
  });

  it("lleva la fecha pedida al interior de los datos y lo dice", () => {
    const inside = (day: string) => chooseDay(day, "2021-01-04", "2022-12-30");
    expect(inside("")).toEqual({ day: "2022-12-30", moved: false });
    expect(inside("2022-03-15")).toEqual({ day: "2022-03-15", moved: false });
    expect(inside("1999-01-01")).toEqual({ day: "2021-01-04", moved: true });
    expect(inside("2030-01-01")).toEqual({ day: "2022-12-30", moved: true });
    expect(inside("<script>")).toEqual({ day: "2022-12-30", moved: true });
  });

  it("resta meses cruzando años", () => {
    expect(monthsBefore("2022-03-15", 6)).toBe("2021-09-15");
  });

  it("escribe direcciones sin parámetros vacíos", () => {
    expect(marketHref("/market", { q: "a&b", fecha: undefined })).toBe("/market?q=a%26b");
    expect(marketHref("/market", {})).toBe("/market");
  });
});

describe("gráfico", () => {
  const gap = {
    first_session: "2022-01-04",
    last_session: "2022-01-06",
    sessions: 3,
    reason: "suspended",
  } as const;

  it("deja sitio a las sesiones sin precio", () => {
    const { slots, total } = layout([bar("2022-01-03", "1"), bar("2022-01-07", "2")], [gap]);
    expect(slots.map(({ start, size }) => [start, size])).toEqual([
      [0, 1],
      [1, 3],
      [4, 1],
    ]);
    expect(total).toBe(5);
  });

  it("no reserva sitio para antes de cotizar ni para después de la exclusión", () => {
    const outside = [
      { ...gap, reason: "not_listed" as const },
      { ...gap, reason: "delisted" as const },
    ];
    expect(layout([bar("2022-01-03", "1")], outside).total).toBe(1);
  });

  it("no compara a través de un hueco ni de un split", () => {
    const days = [bar("2022-01-03", "1"), bar("2022-01-07", "1.1"), bar("2022-01-10", "11")];
    const together = layout(days, []).slots;
    expect(dayChange(together, 1, [])).toBeCloseTo(0.1);
    expect(dayChange(together, 2, ["2022-01-10"])).toBeNull();
    expect(dayChange(together, 0, [])).toBeNull();
    expect(dayChange(layout(days, [gap]).slots, 2, [])).toBeNull();
  });

  it("elige marcas redondas dentro del rango", () => {
    expect(ticks(1.13, 2.9)).toEqual([1.5, 2, 2.5]);
    expect(ticks(0.051, 0.058)).toEqual([0.052, 0.054, 0.056, 0.058]);
    expect(ticks(3, 3)).toEqual([3]);
  });
});
