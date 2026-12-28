import { expect, test } from "vitest";
import type { BacktestMetric } from "./api/types";
import {
  chosenRuns,
  falls,
  formatMetric,
  others,
  pick,
  plainNumber,
  readPage,
  runName,
} from "./backtest";

const metric = (key: string, unit: BacktestMetric["unit"], value: string | null) =>
  ({ key, unit, value, label: key, formula: "", reason: null }) as BacktestMetric;

test("una medida sin valor es N/A, nunca cero", () => {
  expect(formatMetric(metric("profit_factor", "ratio", null))).toBe("N/A");
  expect(formatMetric(metric("net", "usd", "0"))).toBe("0,00 USD");
});

test("cada unidad se escribe a su manera, con signo donde importa", () => {
  expect(formatMetric(metric("net", "usd", "1234.5"))).toBe("+1.234,50 USD");
  expect(formatMetric(metric("commissions", "usd", "12"))).toBe("12,00 USD");
  expect(formatMetric(metric("return", "percent", "-0.0512"))).toBe("-5,12 %");
  expect(formatMetric(metric("median_sessions", "sessions", "2.5"))).toBe("2,5 sesiones");
});

test("ninguna medida se pierde al repartirlas", () => {
  const all = [metric("net", "usd", "1"), metric("nueva", "ratio", "1")];
  expect(pick(all, ["net"]).length + others(all).length).toBe(2);
});

test("la caída se mide desde el máximo anterior", () => {
  expect(falls([1000, 1200, 900, 1200])).toEqual([0, 0, -0.25, 0]);
});

test("una página que no existe es la primera", () => {
  expect(["", "0", "-1", "2", "x"].map(readPage)).toEqual([1, 1, 1, 2, 1]);
});

test("cada backtest se distingue por su nombre, también las variantes", () => {
  const run = { version: 2, part: "out_of_sample", scenario: "stress", change: null } as const;
  expect(runName(run)).toBe("Versión 2 · Prueba final · Costes: estrés");
  const change = { path: "exit.max_sessions", value: "4", text: "Salida: 4" };
  expect(runName({ ...run, part: "in_sample", change })).toContain("Ajuste · Costes: estrés · Sal");
});

test("de la dirección solo se leen identificadores, sin repetir", () => {
  const id = "3fa85f64-5717-4562-b3fc-2c963f66afa6";
  expect(chosenRuns([id, id, "../../otro"])).toEqual([id]);
  expect(chosenRuns(id)).toEqual([id]);
  expect(chosenRuns(undefined)).toEqual([]);
});

test("los números de las reglas no llevan ceros de más", () => {
  expect(["20", "2.2", "0.000001"].map(plainNumber)).toEqual(["20", "2,2", "0,000001"]);
});
