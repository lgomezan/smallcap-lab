import type {
  Bars,
  ExperienceLevel,
  Goal,
  InstrumentSummary,
  Kind,
  LessonStatus,
  Level,
  MarketAction,
  Metric,
  PriceBasis,
  Role,
} from "./api/types";

export const ROLE_LABELS: Record<Role, string> = {
  learner: "Aprendiz",
  researcher: "Investigador/a",
  admin: "Administración",
};

export const LEVEL_LABELS: Record<ExperienceLevel, { label: string; hint: string }> = {
  none: { label: "Empiezo desde cero", hint: "Nunca he comprado ni analizado una acción." },
  basic: { label: "Conozco lo básico", hint: "Sé qué es una acción, un ticker y una orden." },
  intermediate: { label: "Ya analizo gráficos", hint: "Entiendo velas, volumen y tendencias." },
  advanced: { label: "Tengo experiencia", hint: "He operado o he probado estrategias." },
};

export const GOAL_LABELS: Record<Goal, string> = {
  understand_market: "Entender cómo funciona el mercado",
  read_charts: "Aprender a leer gráficos",
  manage_risk: "Gestionar el riesgo",
  research_history: "Investigar casos históricos",
  test_strategies: "Poner a prueba estrategias",
};

export function weeklyTimeLabel(minutes: number): string {
  if (minutes < 60) return `${minutes} min a la semana`;
  const hours = Math.floor(minutes / 60);
  const rest = minutes % 60;
  return `${hours} h${rest ? ` ${rest} min` : ""} a la semana`;
}

const dateTime = new Intl.DateTimeFormat("es-ES", {
  dateStyle: "medium",
  timeStyle: "short",
  timeZone: "UTC",
});
const date = new Intl.DateTimeFormat("es-ES", { dateStyle: "long", timeZone: "UTC" });

export const formatDateTime = (iso: string) => `${dateTime.format(new Date(iso))} UTC`;
export const formatDate = (iso: string) => date.format(new Date(iso));

/** Short, readable name for a browser session; falls back to an honest "unknown". */
export function describeUserAgent(userAgent: string): string {
  const browser =
    [
      ["Edg/", "Edge"],
      ["Firefox/", "Firefox"],
      ["Chrome/", "Chrome"],
      ["Safari/", "Safari"],
    ].find(([token]) => userAgent.includes(token!))?.[1] ?? "Navegador desconocido";
  const system = [
    ["Android", "Android"],
    ["iPhone", "iPhone"],
    ["iPad", "iPad"],
    ["Windows", "Windows"],
    ["Mac OS", "macOS"],
    ["Linux", "Linux"],
  ].find(([token]) => userAgent.includes(token!))?.[1];
  return system ? `${browser} en ${system}` : browser;
}

const formatters = new Map<number, Intl.NumberFormat>();

/** Spanish format, grouping four-digit numbers too: 4.115,00. */
export function formatNumber(value: number, decimals = 0): string {
  let format = formatters.get(decimals);
  if (!format) {
    format = new Intl.NumberFormat("es-ES", {
      minimumFractionDigits: decimals,
      maximumFractionDigits: decimals,
      useGrouping: "always",
    });
    formatters.set(decimals, format);
  }
  return format.format(value);
}
export const formatPercent = (ratio: number, decimals = 1) =>
  `${formatNumber(ratio * 100, decimals)} %`;

export const CONTENT_LEVELS: Record<Level, string> = {
  beginner: "Inicial",
  intermediate: "Intermedio",
  advanced: "Avanzado",
};

export const KIND_LABELS: Record<Kind, string> = {
  lesson: "Lección",
  platform: "Herramienta",
  person: "Persona y metodología",
  term: "Término del glosario",
  quiz: "Test",
};

export const STATUS_LABELS: Record<LessonStatus, string> = {
  not_started: "Sin empezar",
  in_progress: "En curso",
  completed: "Completada",
};

/** [2, 5, 6] -> "2, 5 y 6" */
export const formatList = (values: (string | number)[]) =>
  new Intl.ListFormat("es", { type: "conjunction" }).format(values.map(String));

const newYork = new Intl.DateTimeFormat("es-ES", {
  dateStyle: "medium",
  timeStyle: "short",
  timeZone: "America/New_York",
});
const shortDate = new Intl.DateTimeFormat("es-ES", { dateStyle: "medium", timeZone: "UTC" });

/** Market times are read in the time of the exchange. */
export const formatNewYork = (iso: string) => `${newYork.format(new Date(iso))} (Nueva York)`;
export const formatShortDate = (iso: string) => shortDate.format(new Date(iso));

/** Below one dollar, two decimals would hide the movements. */
export const formatPrice = (value: number) => formatNumber(value, value < 1 ? 4 : 2);

export const INSTRUMENT_TYPES: Record<InstrumentSummary["instrument_type"], string> = {
  common_stock: "Acción ordinaria",
  adr: "ADR",
  etf: "ETF",
};

export const LISTING_LABELS: Record<InstrumentSummary["status"], string> = {
  listed: "Cotiza",
  suspended: "Suspendida",
  delisted: "Excluida de bolsa",
};

export const METRIC_LABELS: Record<Metric, string> = {
  market_cap: "Capitalización",
  shares_outstanding: "Acciones en circulación",
  revenue: "Ingresos",
};

export const ABSENCE_LABELS: Record<Bars["absences"][number]["reason"], string> = {
  not_listed: "todavía no cotizaba",
  suspended: "cotización suspendida",
  delisted: "ya no cotizaba",
  no_coverage: "la fuente no tiene datos",
  unknown: "motivo desconocido",
};

export const CONFIDENCE_LABELS = { high: "alta", medium: "media", low: "baja" } as const;

export function describeAction(action: MarketAction): string {
  switch (action.action_type) {
    case "split": {
      const { shares_before: before, shares_after: after } = action;
      if (!before || !after) return "Split";
      return `${after < before ? "Reverse split" : "Split"}: ${before} → ${after}`;
    }
    case "cash_dividend":
      return action.amount
        ? `Dividendo: ${formatNumber(Number(action.amount), 4)} USD por acción`
        : "Dividendo";
    case "delisting":
      return action.note ? `Exclusión de bolsa: ${action.note}` : "Exclusión de bolsa";
    case "suspension":
      return "Suspensión de la cotización";
    case "resumption":
      return "Vuelta a la cotización";
  }
}

export const PRICE_BASIS: Record<
  PriceBasis,
  { label: string; param: string | undefined; text: string }
> = {
  raw: {
    label: "Sin ajustar",
    param: undefined,
    text: "Precios sin ajustar: los que se pagaron ese día. Un split se ve como un salto.",
  },
  split_adjusted: {
    label: "Ajustado por splits",
    param: "ajustado",
    text: "Precios y volumen ajustados por los splits en vigor en la fecha elegida, para poder compararlos. Los dividendos no se descuentan.",
  },
};

export const VERDICTS = {
  passed: "Apto, sin avisos",
  warnings: "Apto, con avisos",
  blocked: "Bloqueado",
} as const;

export const SEVERITIES = { critical: "Crítico", warning: "Aviso", info: "Información" } as const;

/** What each quality rule looks for. */
export const RULES: Record<string, string> = {
  ohlc_inconsistent: "Máximo o mínimo incoherentes con la apertura y el cierre",
  price_not_positive: "Precio nulo o negativo",
  volume_negative: "Volumen negativo",
  duplicate_bar: "Precio repetido para la misma sesión",
  unknown_source: "Registro de una fuente desconocida",
  unknown_instrument: "Precio de un instrumento desconocido",
  bar_without_session: "Precio en un día sin sesión",
  bar_outside_listing: "Precio de una empresa que no cotizaba",
  symbol_overlap: "Un ticker con dos empresas a la vez",
  available_before_published: "Disponible antes de publicarse",
  split_not_in_prices: "Split que no se refleja en los precios",
  extreme_move: "Salto extremo sin split que lo explique",
  unexplained_absence: "Sesiones sin precio y sin explicación",
  publication_time_unknown: "Sin fecha de publicación",
  universe_incomplete: "Pueden faltar empresas que dejaron de cotizar",
  source_gap: "Sesiones que la fuente no tiene",
  zero_volume: "Sesiones sin negociación",
};
