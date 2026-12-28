import type { ExperienceLevel, Goal, Kind, LessonStatus, Level, Role } from "./api/types";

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
