import type { StrategyCondition, StrategyDefinition, StrategyRules } from "./api/types";

/**
 * What is typed in the wizard: always text, and empty when it has not been decided. The server
 * decides what is valid; here nothing is filled in on the person's behalf.
 */
export type Measure = {
  kind: "" | "bar" | "rolling" | "change" | "number";
  field: string;
  sessionsAgo: string;
  summary: string;
  sessions: string;
  includesToday: "" | "yes" | "no";
  times: string;
  value: string;
};
export type ConditionForm = { id: number; left: Measure; op: string; right: Measure };

export type StrategyForm = {
  title: string;
  hypothesis: string;
  refutedIf: string;
  exchanges: string[];
  types: string[];
  minimumClose: string;
  capMinimum: string;
  capMaximum: string;
  dollarVolume: string;
  dollarSessions: string;
  entry: ConditionForm[];
  exit: ConditionForm[];
  maxSessions: string;
  delisting: string;
  cash: string;
  position: string; // %
  usesRisk: boolean;
  risk: string; // %
  atrSessions: string;
  atrTimes: string;
  maxPositions: string;
  volume: string; // %
  volumeSessions: string;
  priority: string;
  commission: string;
  optimistic: string; // %
  base: string; // %
  stress: string; // %
  snapshot: string;
  start: string;
  inSampleEnd: string;
  outOfSampleStart: string;
  end: string;
};

const MEASURE: Measure = {
  kind: "",
  field: "",
  sessionsAgo: "0",
  summary: "",
  sessions: "",
  includesToday: "",
  times: "1",
  value: "",
};

let last = 0;
export const newCondition = (): ConditionForm => ({
  id: ++last,
  left: MEASURE,
  op: "",
  right: MEASURE,
});

export const EMPTY: StrategyForm = {
  title: "",
  hypothesis: "",
  refutedIf: "",
  exchanges: [],
  types: [],
  minimumClose: "",
  capMinimum: "",
  capMaximum: "",
  dollarVolume: "",
  dollarSessions: "",
  entry: [],
  exit: [],
  maxSessions: "",
  delisting: "announced_amount_or_nothing", // the careful one
  cash: "",
  position: "",
  usesRisk: false,
  risk: "",
  atrSessions: "",
  atrTimes: "",
  maxPositions: "",
  volume: "",
  volumeSessions: "",
  priority: "",
  commission: "",
  optimistic: "",
  base: "",
  stress: "",
  snapshot: "",
  start: "",
  inSampleEnd: "",
  outOfSampleStart: "",
  end: "",
};

/** Moves the decimal point in the text: 0.1 × 100 with floats would not always come back. */
function shift(text: string, places: number): string {
  const sign = text.startsWith("-") ? "-" : "";
  const [whole = "", decimals = ""] = text.replace("-", "").split(".");
  const digits = whole + decimals;
  const point = whole.length + places;
  const all = digits.padStart(digits.length + Math.max(0, 1 - point), "0");
  const at = Math.max(point, 1);
  const filled = all.padEnd(at, "0");
  const result = `${filled.slice(0, at)}.${filled.slice(at)}`;
  const plain = result
    .replace(/0+$/, "")
    .replace(/\.$/, "")
    .replace(/^0+(?=\d)/, "");
  return plain === "0" ? "0" : sign + plain;
}

type Value = string | number | null | undefined;
const typed = (value: Value) => (value === null || value === undefined ? "" : String(value));
const asPercent = (value: Value) => (typed(value) === "" ? "" : shift(typed(value), 2));

const NUMBER = /^-?\d+(\.\d+)?$/;
/** Accepts the decimal comma. What is not a number goes as it is, for the server to explain. */
export function exact(text: string): string | null {
  const clean = text.trim().replace(",", ".");
  return clean === "" ? null : clean;
}
const whole = (text: string) => (/^\d+$/.test(text.trim()) ? Number(text) : exact(text));
const ratio = (text: string, places = -2) => {
  const value = exact(text);
  return value && NUMBER.test(value) ? shift(value, places) : value;
};

function measureForm(
  operand: StrategyCondition["left"] | StrategyCondition["right"],
  percent: boolean,
): Measure {
  switch (operand.kind) {
    case "bar":
      return {
        ...MEASURE,
        kind: "bar",
        field: operand.field,
        sessionsAgo: typed(operand.sessions_ago),
      };
    case "rolling":
      return {
        ...MEASURE,
        kind: "rolling",
        field: operand.field,
        summary: operand.summary,
        sessions: typed(operand.sessions),
        includesToday: operand.includes_today ? "yes" : "no",
        times: typed(operand.times),
      };
    case "change":
      return { ...MEASURE, kind: "change", sessions: typed(operand.sessions) };
    case "number":
      return {
        ...MEASURE,
        kind: "number",
        value: percent ? asPercent(operand.value) : typed(operand.value),
      };
  }
}

export const conditionForm = (rule: StrategyCondition): ConditionForm => ({
  id: ++last,
  left: measureForm(rule.left, false),
  op: rule.op,
  right: measureForm(rule.right, rule.left.kind === "change"),
});

export function readRules(rules: StrategyRules | StrategyDefinition): StrategyForm {
  const { metadata, universe, entry, exit, sizing, portfolio, costs } = rules;
  const dates = "validation" in rules ? rules.validation : null;
  return {
    title: metadata.title,
    hypothesis: metadata.hypothesis,
    refutedIf: metadata.refuted_if,
    exchanges: universe.exchanges,
    types: universe.instrument_types,
    minimumClose: typed(universe.minimum_close),
    capMinimum: typed(universe.market_cap?.minimum),
    capMaximum: typed(universe.market_cap?.maximum),
    dollarVolume: typed(universe.liquidity?.minimum_dollar_volume),
    dollarSessions: typed(universe.liquidity?.sessions),
    entry: entry.all.map(conditionForm),
    exit: exit.any.map(conditionForm),
    maxSessions: typed(exit.max_sessions),
    delisting: exit.delisting,
    cash: typed(sizing.initial_cash),
    position: asPercent(sizing.position_fraction),
    usesRisk: sizing.risk !== null,
    risk: asPercent(sizing.risk?.fraction),
    atrSessions: typed(sizing.risk?.atr_sessions),
    atrTimes: typed(sizing.risk?.atr_times),
    maxPositions: typed(portfolio.max_positions),
    volume: asPercent(portfolio.volume_fraction),
    volumeSessions: typed(portfolio.volume_sessions),
    priority: portfolio.priority,
    commission: typed(costs.commission_per_order),
    optimistic: shift(typed(costs.slippage_bps_optimistic), -2),
    base: shift(typed(costs.slippage_bps_base), -2),
    stress: shift(typed(costs.slippage_bps_stress), -2),
    snapshot: dates?.snapshot_id ?? "",
    start: dates?.start ?? "",
    inSampleEnd: dates?.in_sample_end ?? "",
    outOfSampleStart: dates?.out_of_sample_start ?? "",
    end: dates?.end ?? "",
  };
}

function operand(m: Measure, percent: boolean) {
  switch (m.kind) {
    case "bar":
      return { kind: m.kind, field: m.field, sessions_ago: whole(m.sessionsAgo) };
    case "rolling":
      return {
        kind: m.kind,
        summary: m.summary,
        field: m.field,
        sessions: whole(m.sessions),
        includes_today: m.includesToday === "" ? null : m.includesToday === "yes",
        times: exact(m.times),
      };
    case "change":
      return { kind: m.kind, sessions: whole(m.sessions) };
    case "number":
      return { kind: m.kind, value: percent ? ratio(m.value) : exact(m.value) };
    case "":
      return {};
  }
}

const condition = ({ left, op, right }: ConditionForm) => ({
  left: operand(left, false),
  op,
  right: operand(right, left.kind === "change"),
});

/** The same shape as a definition, but not known to be one until the server has reviewed it. */
export function toDefinition(form: StrategyForm): Record<string, unknown> {
  const cap = form.capMinimum || form.capMaximum;
  const liquidity = form.dollarVolume || form.dollarSessions;
  return {
    schema_version: "1.0",
    bar: "1d",
    decided: "after_close",
    metadata: { title: form.title, hypothesis: form.hypothesis, refuted_if: form.refutedIf },
    universe: {
      exchanges: form.exchanges,
      instrument_types: form.types,
      minimum_close: exact(form.minimumClose),
      market_cap: cap ? { minimum: exact(form.capMinimum), maximum: exact(form.capMaximum) } : null,
      liquidity: liquidity
        ? {
            minimum_dollar_volume: exact(form.dollarVolume),
            sessions: whole(form.dollarSessions),
          }
        : null,
    },
    entry: { all: form.entry.map(condition), fill: "next_open", without_price: "cancel" },
    exit: {
      any: form.exit.map(condition),
      max_sessions: whole(form.maxSessions),
      fill: "next_open",
      without_price: "retry_next_session",
      delisting: form.delisting,
    },
    sizing: {
      initial_cash: exact(form.cash),
      position_fraction: ratio(form.position),
      risk: form.usesRisk
        ? {
            fraction: ratio(form.risk),
            atr_sessions: whole(form.atrSessions),
            atr_times: exact(form.atrTimes),
          }
        : null,
    },
    portfolio: {
      max_positions: whole(form.maxPositions),
      volume_fraction: ratio(form.volume),
      volume_sessions: whole(form.volumeSessions),
      priority: form.priority,
      short_selling: false,
      margin: false,
    },
    costs: {
      commission_per_order: exact(form.commission),
      slippage_bps_optimistic: ratio(form.optimistic, 2),
      slippage_bps_base: ratio(form.base, 2),
      slippage_bps_stress: ratio(form.stress, 2),
    },
    validation: {
      snapshot_id: form.snapshot,
      start: form.start,
      in_sample_end: form.inSampleEnd,
      out_of_sample_start: form.outOfSampleStart,
      end: form.end,
    },
  };
}

export const STEPS = [
  { id: "metadata", label: "Idea" },
  { id: "universe", label: "Universo" },
  { id: "entry", label: "Entrada" },
  { id: "exit", label: "Salida" },
  { id: "sizing", label: "Tamaño" },
  { id: "costs", label: "Costes" },
  { id: "validation", label: "Periodo" },
  { id: "review", label: "Revisión" },
] as const;
export type StepId = (typeof STEPS)[number]["id"];

const NAMES: Record<string, string> = {
  title: "Nombre",
  hypothesis: "Hipótesis",
  refuted_if: "Se descarta si",
  exchanges: "Bolsas",
  instrument_types: "Instrumentos",
  minimum_close: "Cierre mínimo",
  market_cap: "Capitalización",
  liquidity: "Dinero negociado",
  max_sessions: "Tiempo máximo",
  delisting: "Si la excluyen de bolsa",
  initial_cash: "Capital inicial",
  position_fraction: "Máximo por posición",
  risk: "Ajuste por volatilidad",
  max_positions: "Posiciones a la vez",
  volume_fraction: "Límite por volumen",
  volume_sessions: "Sesiones del volumen medio",
  priority: "Si hay más señales que sitio",
  commission_per_order: "Comisión",
  slippage_bps_optimistic: "Slippage optimista",
  slippage_bps_base: "Slippage base",
  slippage_bps_stress: "Slippage de estrés",
  snapshot_id: "Datos",
  start: "Inicio",
  in_sample_end: "Fin del ajuste",
  out_of_sample_start: "Inicio de la prueba final",
  end: "Fin",
};

/** Where a problem is, in the words of the form. */
export function locate(path: string): { step: StepId; label: string } {
  const [section = "", name = "", index] = path.split(".");
  const step = section === "portfolio" ? "sizing" : section;
  const known = STEPS.find((s) => s.id === step) ?? STEPS[0];
  if (name === "all" || name === "any")
    return {
      step: known.id,
      label: index === undefined ? "Condiciones" : `Condición ${Number(index) + 1}`,
    };
  return { step: known.id, label: NAMES[name] ?? known.label };
}

/** 70 % of the days to decide the rules and the rest kept apart. */
export function split(first: string, final: string) {
  const day = 86_400_000;
  const [from, to] = [Date.parse(first), Date.parse(final)];
  const cut = from + Math.floor(((to - from) / day) * 0.7) * day;
  const iso = (time: number) => new Date(time).toISOString().slice(0, 10);
  return { start: first, inSampleEnd: iso(cut), outOfSampleStart: iso(cut + day), end: final };
}
