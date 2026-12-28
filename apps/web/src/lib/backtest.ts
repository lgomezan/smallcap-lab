import type { Backtest, BacktestMetric } from "./api/types";
import { formatNumber, formatPercent } from "./labels";

export type Scenario = Backtest["scenario"];

export const SCENARIOS: Record<Scenario, { label: string; text: string }> = {
  optimistic: { label: "Optimista", text: "Costes bajos. Sirve de techo, no de previsión." },
  base: { label: "Base", text: "Los costes que crees razonables." },
  stress: { label: "Estrés", text: "Costes altos. Si solo gana con costes bajos, desconfía." },
};

export const STATUSES: Record<Backtest["status"], string> = {
  queued: "En cola",
  running: "En marcha",
  succeeded: "Terminado",
  failed: "Sin resultado",
  cancelled: "Cancelado",
};

export const PARTS: Record<Backtest["part"], string> = {
  in_sample: "Ajuste",
  out_of_sample: "Prueba final",
};

export const CHECK_STATES = { ok: "Bien", warning: "Atención", pending: "Pendiente" } as const;

const PLAIN = new Intl.NumberFormat("es-ES", { maximumFractionDigits: 6 });

/** A number of the rules, as it was written: without zeros that nobody typed. */
export const plainNumber = (value: string) => PLAIN.format(Number(value));

/** Everything that tells one backtest from another, in one line. */
export const runName = ({
  version,
  part,
  scenario,
  change,
}: Pick<Backtest, "version" | "part" | "scenario" | "change">) =>
  [
    `Versión ${version}`,
    PARTS[part],
    `Costes: ${SCENARIOS[scenario].label.toLowerCase()}`,
    ...(change ? [change.text] : []),
  ].join(" · ");

export const MAX_COMPARED = 4;

/** As text and without repeats. What is not an identifier is left out: the server says the rest. */
export const chosenRuns = (value: string | string[] | undefined) =>
  [...new Set([value ?? []].flat())].filter((id) => /^[0-9a-f-]{36}$/.test(id));

/** As in the rest of the site: files keep it without the accent. */
export const DEMO = "SINTÉTICO/DEMO";

export const isActive = (status: Backtest["status"]) => status === "queued" || status === "running";

export function formatUsd(value: string | number, sign = false): string {
  const number = Number(value);
  return `${sign && number > 0 ? "+" : ""}${formatNumber(number, 2)} USD`;
}

export function formatRatio(value: string | number, sign = false): string {
  const number = Number(value);
  return `${sign && number > 0 ? "+" : ""}${formatPercent(number, 2)}`;
}

const SIGNED = new Set(["net", "return", "expectancy", "average_gain", "average_loss", "cagr"]);

export function formatMetric({ key, unit, value }: BacktestMetric): string {
  if (value === null) return "N/A";
  const sign = SIGNED.has(key);
  switch (unit) {
    case "usd":
      return formatUsd(value, sign);
    case "percent":
      return formatRatio(value, sign);
    case "ratio":
      return formatNumber(Number(value), 2);
    case "count":
      return formatNumber(Number(value));
    case "sessions":
      return `${formatNumber(Number(value), Number(value) % 1 ? 1 : 0)} sesiones`;
  }
}

export const MAIN = ["net", "return", "drawdown", "closed", "win_rate", "profit_factor"];
export const COSTS = ["commissions", "slippage", "dividends", "turnover"];

/** The rest keeps the order of the server. */
export const pick = (metrics: BacktestMetric[], keys: string[]) =>
  keys.flatMap((key) => metrics.filter((metric) => metric.key === key));
export const others = (metrics: BacktestMetric[]) =>
  metrics.filter((metric) => ![...MAIN, ...COSTS].includes(metric.key));

export const readPage = (text: string): number => (/^[1-9]\d{0,4}$/.test(text) ? Number(text) : 1);

/** The fall from the highest point so far, at each close. */
export function falls(values: number[]): number[] {
  let top = -Infinity;
  return values.map((value) => {
    top = Math.max(top, value);
    return top > 0 ? value / top - 1 : 0;
  });
}
