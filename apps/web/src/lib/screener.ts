/** The screener's form: from the address to the question for the API, and back. Pure. */
import type {
  InstrumentSummary,
  ScreenerDefinition,
  ScreenerField,
  ScreenerResult,
  ScreenerRow,
} from "./api/types";
import { formatNumber, formatPercent, formatPrice } from "./labels";
import { textParam, type Query } from "./market";

type Flag = ScreenerRow["flags"][number];
type Verdict = ScreenerRow["verdict"];
type Missing = ScreenerRow["missing"][string];
type Availability = ScreenerResult["criteria"][number]["availability"];

type FieldInfo = {
  /** Name in the address. */
  param: string;
  label: string;
  /** What the person types, and how many of the API's units it is. */
  unit: string;
  scale: number;
  /** For the narrow columns of a table. */
  short: string;
  help: string;
  term?: string;
  format: (value: number) => string;
};

const signed = (value: number) => `${value > 0 ? "+" : ""}${formatPercent(value)}`;
const millions = (value: number) => `${formatNumber(value / 1e6, value < 1e7 ? 2 : 0)} M`;

export const FIELDS: Record<ScreenerField, FieldInfo> = {
  price: {
    param: "precio",
    label: "Precio de cierre",
    short: "Cierre",
    unit: "USD",
    scale: 1,
    help: "El que se pagó ese día, sin ajustar.",
    format: formatPrice,
  },
  change_1: {
    param: "cambio1",
    label: "Cambio en 1 sesión",
    short: "1 sesión",
    unit: "%",
    scale: 0.01,
    help: "Entre cierres, ajustado por splits.",
    format: signed,
  },
  change_5: {
    param: "cambio5",
    label: "Cambio en 5 sesiones",
    short: "5 sesiones",
    unit: "%",
    scale: 0.01,
    help: "Más o menos una semana, ajustado por splits.",
    format: signed,
  },
  change_20: {
    param: "cambio20",
    label: "Cambio en 20 sesiones",
    short: "20 sesiones",
    unit: "%",
    scale: 0.01,
    help: "Más o menos un mes, ajustado por splits.",
    format: signed,
  },
  from_high_20: {
    param: "max20",
    label: "Distancia al máximo de 20 sesiones",
    short: "Máx. 20",
    unit: "%",
    scale: 0.01,
    help: "Cierre frente al precio más alto de las 20 anteriores. Desde 0, lo iguala o supera.",
    format: signed,
  },
  from_high_50: {
    param: "max50",
    label: "Distancia al máximo de 50 sesiones",
    short: "Máx. 50",
    unit: "%",
    scale: 0.01,
    help: "Igual, con las 50 sesiones anteriores.",
    format: signed,
  },
  relative_volume_20: {
    param: "rvol",
    label: "Volumen relativo",
    short: "RVOL",
    unit: "veces",
    scale: 1,
    help: "Volumen del día entre la media de las 20 sesiones anteriores, sin contar la actual.",
    term: "volumen-relativo",
    format: (value) => `${formatNumber(value, 2)}×`,
  },
  average_volume_20: {
    param: "volumen",
    label: "Volumen medio",
    short: "Vol. medio",
    unit: "acciones",
    scale: 1,
    help: "Media de las 20 sesiones anteriores, ajustada por splits.",
    term: "volumen",
    format: (value) => formatNumber(value),
  },
  average_dollar_volume_20: {
    param: "dolares",
    label: "Volumen monetario medio",
    short: "Vol. USD",
    unit: "millones USD",
    scale: 1e6,
    help: "Media diaria de cierre × volumen en las 20 sesiones anteriores.",
    term: "volumen-monetario",
    format: millions,
  },
  market_cap: {
    param: "cap",
    label: "Capitalización",
    short: "Capitaliz.",
    unit: "millones USD",
    scale: 1e6,
    help: "La última publicada antes de esa fecha. Si no se conocía, la empresa no pasa el filtro.",
    term: "capitalizacion-bursatil",
    format: millions,
  },
};

export const FIELD_NAMES = Object.keys(FIELDS) as ScreenerField[];

export const FIELD_GROUPS: { title: string; fields: ScreenerField[] }[] = [
  {
    title: "Precio y tamaño",
    fields: ["price", "market_cap", "average_volume_20", "average_dollar_volume_20"],
  },
  { title: "Movimiento", fields: ["change_1", "change_5", "change_20"] },
  { title: "Máximos y actividad", fields: ["from_high_20", "from_high_50", "relative_volume_20"] },
];

export const FLAG_LABELS: Record<Flag, string> = {
  recent_split: "Split reciente",
  announced_event: "Evento anunciado",
  missing_sessions: "Sesiones sin precio",
};

export const VERDICT_LABELS: Record<Verdict, string> = {
  matched: "Cumplen",
  not_met: "No cumplen los límites",
  missing_data: "Faltan datos para decidirlo",
  flagged: "Tienen un aviso que has excluido",
  exchange: "Otra bolsa",
  instrument_type: "Otro tipo de instrumento",
  suspended: "Cotización suspendida",
  delisted: "Ya no cotizaban",
};

export const MISSING_LABELS: Record<Missing, string> = {
  before_data: "los datos no empiezan tan atrás",
  recently_listed: "cotizaba desde hacía poco",
  missing_session: "falta alguna sesión",
  no_volume: "sin volumen",
  not_known: "no se conocía",
  outdated: "dato demasiado antiguo",
};

export const AVAILABILITY_LABELS: Record<Availability, string> = {
  available: "Disponible",
  partial: "Falta en algunas",
  missing: "Falta en todas",
  not_valid: "No válido para esa fecha",
};

/** Starting points to learn how the filters work. None of them is a recommendation. */
export const EXAMPLES: { label: string; params: Record<string, string> }[] = [
  { label: "Ruptura de máximos con volumen", params: { max20_min: "0", rvol_min: "1.5" } },
  { label: "Caída fuerte en una semana", params: { cambio5_max: "-10" } },
  { label: "Capitalización de 50 a 300 millones", params: { cap_min: "50", cap_max: "300" } },
];

const TYPES: InstrumentSummary["instrument_type"][] = ["common_stock", "adr", "etf"];
const EXCHANGES: InstrumentSummary["exchange"][] = ["NASDAQ", "NYSE"];
export const FLAGS = Object.keys(FLAG_LABELS) as Flag[];

type Params = Record<string, string | string[] | undefined>;

function chosen<T extends string>(params: Params, name: string, allowed: T[]): T[] {
  const values = [params[name]].flat();
  return allowed.filter((option) => values.includes(option));
}

export type Form = {
  definition: ScreenerDefinition;
  /** What was typed, to show it again, even if wrong. */
  typed: Record<string, string>;
  errors: string[];
};

export function readForm(params: Params): Form {
  const typed: Record<string, string> = {};
  const errors: string[] = [];
  const criteria: ScreenerDefinition["criteria"] = [];
  for (const field of FIELD_NAMES) {
    const { param, label, scale } = FIELDS[field];
    const limit = (end: "min" | "max"): number | null => {
      const text = textParam(params, `${param}_${end}`).slice(0, 30).replace(",", ".");
      if (!text) return null;
      typed[`${param}_${end}`] = text;
      const value = Number((Number(text) * scale).toFixed(6));
      if (Number.isFinite(value) && Math.abs(value) <= 1e15) return value;
      errors.push(`${label}: «${text}» no es un número válido.`);
      return null;
    };
    const [minimum, maximum] = [limit("min"), limit("max")];
    if (minimum !== null && maximum !== null && minimum > maximum)
      errors.push(`${label}: el mínimo es mayor que el máximo.`);
    else if (minimum !== null || maximum !== null) criteria.push({ field, minimum, maximum });
  }
  const types = chosen(params, "tipo", TYPES);
  const exchanges = chosen(params, "bolsa", EXCHANGES);
  const order = textParam(params, "orden");
  return {
    definition: {
      instrument_types: types.length ? types : ["common_stock"],
      exchanges: exchanges.length ? exchanges : EXCHANGES,
      match: textParam(params, "combinar") === "alguna" ? "any" : "all",
      criteria,
      exclude_flags: chosen(params, "sin", FLAGS),
      order_by: FIELD_NAMES.find((field) => FIELDS[field].param === order) ?? null,
      descending: textParam(params, "sentido") !== "asc",
    },
    typed,
    errors,
  };
}

type SavedDefinition = ScreenerResult["definition"];

/** The address that asks the same question. */
export function formQuery(definition: ScreenerDefinition | SavedDefinition): Query {
  const query: Query = {
    tipo: definition.instrument_types,
    bolsa: definition.exchanges,
    combinar: definition.match === "any" ? "alguna" : undefined,
    sin: definition.exclude_flags,
    orden: definition.order_by ? FIELDS[definition.order_by].param : undefined,
    sentido: definition.descending ? undefined : "asc",
  };
  for (const { field, minimum, maximum } of definition.criteria) {
    const { param, scale } = FIELDS[field];
    const typed = (value: number | string | null | undefined) =>
      value == null ? undefined : String(Number((Number(value) / scale).toPrecision(12)));
    query[`${param}_min`] = typed(minimum);
    query[`${param}_max`] = typed(maximum);
  }
  return query;
}

export function describeCriterion({
  field,
  minimum,
  maximum,
}: Pick<SavedDefinition["criteria"][number], "field" | "minimum" | "maximum">): string {
  const { label, format } = FIELDS[field];
  const [low, high] = [minimum, maximum].map((v) => (v == null ? null : format(Number(v))));
  if (low && high) return low === high ? `${label}: ${low}` : `${label}: de ${low} a ${high}`;
  return low ? `${label}: ${low} o más` : `${label}: ${high} o menos`;
}

/** The figures worth a column: the usual ones and those that were asked about. */
export function columns(definition: SavedDefinition): ScreenerField[] {
  const wanted = new Set<ScreenerField>([
    "price",
    "change_1",
    "relative_volume_20",
    "average_dollar_volume_20",
    "market_cap",
    ...definition.criteria.map((c) => c.field),
    ...(definition.order_by ? [definition.order_by] : []),
  ]);
  return FIELD_NAMES.filter((field) => wanted.has(field));
}
