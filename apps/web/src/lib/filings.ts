/** Documents of the SEC: what each one is, in plain words. */
import { marketDay } from "./market";

/** Those that matter most for a small company, first. */
const NAMED: [string, string][] = [
  ["8-K", "Hecho relevante"],
  ["10-Q", "Informe trimestral"],
  ["10-K", "Informe anual"],
  ["S-1", "Registro para vender acciones"],
  ["S-3", "Registro abreviado para vender acciones"],
  ["424B5", "Folleto de una venta de acciones u otros valores"],
  ["424B3", "Folleto, o cambios en uno anterior"],
  ["NT 10-K", "Aviso de retraso del informe anual"],
  ["NT 10-Q", "Aviso de retraso del informe trimestral"],
  ["4", "Compra o venta de un directivo o gran accionista"],
  ["DEF 14A", "Convocatoria de la junta de accionistas"],
  ["25-NSE", "La bolsa comunica que excluye un valor"],
];
export const FORMS = new Map(NAMED); // a plain object would move "4" to the front

/** An amendment has the same name with "/A". */
export function describeForm(form: string): string | null {
  const name = FORMS.get(form.replace(/\/A$/, ""));
  return name ? (form.endsWith("/A") ? `${name} (corregido)` : name) : null;
}

/** Sections of an 8-K since August 2004. The older numbers mean other things. */
const SECTIONS: Record<string, string> = {
  "1.01": "Contrato importante",
  "1.03": "Quiebra o administración judicial",
  "2.01": "Compra o venta de activos completada",
  "2.02": "Resultados",
  "3.01": "Aviso de exclusión o de incumplir las normas de la bolsa",
  "3.02": "Venta de acciones sin registrar",
  "4.01": "Cambio de auditor",
  "4.02": "Las cuentas anteriores ya no son fiables",
  "5.02": "Cambios en directivos o consejeros",
  "5.03": "Cambios en los estatutos",
  "5.07": "Votaciones de la junta",
  "7.01": "Información a inversores",
  "8.01": "Otros hechos",
  "9.01": "Documentos adjuntos",
};

export const describeItems = (items: string): string[] =>
  items
    .split(",")
    .filter(Boolean)
    .map((code) => (SECTIONS[code] ? `${SECTIONS[code]} (${code})` : `Apartado ${code}`));

export const FIRST_FILINGS = "1993-01-01";

/** The last second of a day in New York, whatever its clock says that day. */
export function endOfDay(day: string): string {
  const summer = `${day}T23:59:59-04:00`;
  const hour = new Intl.DateTimeFormat("en-GB", {
    timeZone: "America/New_York",
    hour: "2-digit",
    hourCycle: "h23",
  }).format(new Date(summer));
  return hour === "23" && marketDay(summer) === day ? summer : `${day}T23:59:59-05:00`;
}
