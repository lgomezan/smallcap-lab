import type { Content, FigureName, Kind } from "@/lib/api/types";
import { CONTENT_LEVELS } from "@/lib/labels";

export type Field = {
  name: string;
  label: string;
  hint?: string;
  type:
    | "line"
    | "url"
    | "date"
    | "number"
    | "prose"
    | "lines"
    | "choice"
    | "sources"
    | "lessons"
    | "terms"
    | "questions";
  options?: [value: string, label: string][];
};

const FIGURES: Record<FigureName, string> = {
  order_book: "Libro de órdenes",
  dilution: "Calculadora de dilución",
  candles: "Velas y volumen",
  split: "Reverse split con y sin ajuste",
  drawdown: "Recuperar una pérdida",
  position_size: "Tamaño de posición y gap",
};

const MARKDOWN = "Markdown: ### para subtítulos, **negrita**, listas y tablas. Sin HTML.";
const ONE_PER_LINE = "Una idea por línea.";
const TITLE: Field[] = [
  { name: "title", label: "Título", type: "line" },
  { name: "summary", label: "Resumen", type: "line" },
];
const SOURCES: Field = { name: "source_ids", label: "Fuentes", type: "sources" };
const lines = (name: string, label: string, hint = ONE_PER_LINE): Field => ({
  name,
  label,
  hint,
  type: "lines",
});
const COMMON: Field[] = [
  { name: "official_url", label: "Página oficial o fuente principal", type: "url" },
  { name: "level", label: "Nivel", type: "choice", options: Object.entries(CONTENT_LEVELS) },
  { name: "checked_on", label: "Fecha de revisión", type: "date" },
];
const CLOSING: Field[] = [
  lines("limitations", "Límites y riesgos"),
  { name: "small_caps", label: "Si se aplica a Small Caps", type: "prose" },
  { name: "lesson_slugs", label: "Lecciones relacionadas", type: "lessons" },
  SOURCES,
];

export const FIELDS: Record<Kind, Field[]> = {
  lesson: [
    ...TITLE,
    { name: "minutes", label: "Minutos de lectura", type: "number" },
    lines("objectives", "Al terminar podrás"),
    { name: "body", label: "Explicación", type: "prose", hint: MARKDOWN },
    {
      name: "figure",
      label: "Figura interactiva",
      type: "choice",
      options: [["", "Ninguna"], ...Object.entries(FIGURES)],
    },
    {
      name: "example",
      label: "Ejemplo",
      type: "prose",
      hint: "Con empresas y precios inventados: se muestra como SINTÉTICO/DEMO.",
    },
    { name: "mistake", label: "Error frecuente", type: "prose" },
    {
      name: "exercise",
      label: "Ejercicio",
      type: "prose",
      hint: "También con datos inventados.",
    },
    { name: "solution", label: "Solución", type: "prose" },
    lines("takeaways", "Qué recordar"),
    SOURCES,
  ],
  platform: [
    ...TITLE,
    { name: "category", label: "Tipo de herramienta", type: "line" },
    ...COMMON,
    { name: "audience", label: "Para quién", type: "line" },
    lines("uses", "Para qué sirve"),
    {
      name: "pricing",
      label: "Precio y licencia",
      type: "line",
      hint: "Si no lo has comprobado en su web, escribe «por verificar».",
    },
    ...CLOSING,
  ],
  person: [
    ...TITLE,
    { name: "strategy_family", label: "Familia de estrategia", type: "line" },
    ...COMMON,
    lines("teachings", "Qué enseña"),
    lines("observable_rules", "Reglas que se pueden observar"),
    lines("discretionary", "Lo que queda a criterio de cada uno"),
    lines(
      "unverified_claims",
      "Resultados que afirma, sin verificar",
      "Una por línea, indicando quién lo afirma.",
    ),
    ...CLOSING,
  ],
  term: [
    { name: "title", label: "Término", type: "line" },
    { name: "summary", label: "Definición corta", type: "line" },
    lines("aliases", "Otros nombres (opcional)", "Uno por línea. También sirven para buscar."),
    { name: "advanced", label: "Con más detalle", type: "prose", hint: MARKDOWN },
    { name: "formula", label: "Fórmula (opcional)", type: "line" },
    {
      name: "example",
      label: "Ejemplo",
      type: "prose",
      hint: "Con empresas y precios inventados: se muestra como SINTÉTICO/DEMO.",
    },
    { name: "risk_note", label: "Ten cuidado", type: "prose" },
    { name: "related_slugs", label: "Términos relacionados", type: "terms" },
    { name: "lesson_slugs", label: "Lecciones donde se explica", type: "lessons" },
    SOURCES,
  ],
  quiz: [...TITLE, { name: "questions", label: "Preguntas", type: "questions" }],
};

export const fieldLabel = (kind: Kind, name: string) =>
  FIELDS[kind].find((field) => field.name === name)?.label ?? name;

/** Text lists drop their blank lines only when saving, not while typing. */
export function cleanContent(content: Content): Content {
  return Object.fromEntries(
    Object.entries(content).map(([name, value]) => [
      name,
      Array.isArray(value) && value.every((item) => typeof item === "string")
        ? value.map((item) => item.trim()).filter(Boolean)
        : value,
    ]),
  ) as Content;
}
