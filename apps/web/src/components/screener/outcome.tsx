import Link from "next/link";
import { Tag } from "@/components/ui";
import type { ScreenerResult, ScreenerRow } from "@/lib/api/types";
import { formatDate, formatList, formatShortDate, INSTRUMENT_TYPES } from "@/lib/labels";
import { marketHref } from "@/lib/market";
import {
  AVAILABILITY_LABELS,
  columns,
  describeCriterion,
  FIELDS,
  FLAG_LABELS,
  MISSING_LABELS,
  VERDICT_LABELS,
} from "@/lib/screener";

export const PAGE_SIZE = 25;

export type View = { excluded: boolean; page: number };

/** Which part of the answer is on the screen. */
export function readView(params: Record<string, string | string[] | undefined>): View {
  const page = Number(params.pagina);
  return {
    excluded: params.ver === "excluidas",
    page: Number.isInteger(page) && page >= 1 && page <= 1000 ? page : 1,
  };
}

export const viewQuery = ({ excluded, page }: View) => ({
  show: excluded ? ("excluded" as const) : ("matched" as const),
  limit: PAGE_SIZE,
  offset: (page - 1) * PAGE_SIZE,
});

const link = "inline-flex min-h-11 items-center font-medium underline underline-offset-4";
const cell = "px-3 py-2.5";

export function Outcome({
  result,
  view,
  href,
  place,
}: {
  result: ScreenerResult;
  view: View;
  /** Address of another part of this same answer. */
  href: (view: View) => string;
  /** Date and data for the links to each company. */
  place: { datos: string; fecha: string; busqueda?: string };
}) {
  const { counts, criteria, definition, total, rows } = result;
  const matched = counts.matched ?? 0;
  const everything = Object.values(counts).reduce((sum, n) => sum + n, 0);
  const reasons = (Object.keys(VERDICT_LABELS) as ScreenerRow["verdict"][]).filter(
    (verdict) => verdict !== "matched" && counts[verdict],
  );
  return (
    <section aria-labelledby="resultados" className="mt-10">
      <div className="flex flex-wrap items-center gap-3">
        <h2 id="resultados" className="text-xl">
          {matched === 1 ? "1 cumple" : `${matched} cumplen`}
        </h2>
        {result.dataset.label && <Tag>{result.dataset.label}</Tag>}
      </div>
      <p className="mt-2 max-w-prose text-sm text-muted">
        De {everything} instrumentos conocidos en esa fecha, con el cierre del{" "}
        {formatDate(result.session)}. Cumplir unos límites no dice nada sobre lo que pasó después.
      </p>

      <div className="mt-6 grid items-start gap-8 lg:grid-cols-[2fr_1fr]">
        <div
          className="relative overflow-x-auto"
          role="region"
          aria-labelledby="limites"
          tabIndex={0}
        >
          <table className="w-full text-left text-sm">
            <caption id="limites" className="mb-2 text-left font-medium">
              Qué hizo cada límite{" "}
              {criteria.length > 1 && (
                <span className="font-normal text-muted">
                  ({definition.match === "any" ? "basta con uno" : "se piden todos"})
                </span>
              )}
            </caption>
            <thead className="border-b border-line text-muted">
              <tr>
                {["Límite", "Dato", "Cumplen", "No cumplen", "Sin dato"].map((title) => (
                  <th key={title} scope="col" className="py-2 pr-4 font-medium">
                    {title}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-line">
              {criteria.map((report, index) => {
                const missing = Object.entries(report.missing);
                return (
                  <tr key={report.field}>
                    <th scope="row" className="py-2.5 pr-4 font-normal">
                      {describeCriterion(definition.criteria[index]!)}
                    </th>
                    <td className="py-2.5 pr-4">{AVAILABILITY_LABELS[report.availability]}</td>
                    <td className="py-2.5 pr-4 font-mono">{report.met}</td>
                    <td className="py-2.5 pr-4 font-mono">{report.not_met}</td>
                    <td className="py-2.5 pr-4">
                      {missing.length === 0 ? (
                        <span className="font-mono">0</span>
                      ) : (
                        formatList(
                          missing.map(
                            ([reason, n]) =>
                              `${n} (${MISSING_LABELS[reason as keyof typeof MISSING_LABELS]})`,
                          ),
                        )
                      )}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
        <div>
          <h3 className="mb-2 text-sm font-medium">Por qué se quedan fuera</h3>
          {reasons.length === 0 ? (
            <p className="text-sm text-muted">No se queda fuera ninguno.</p>
          ) : (
            <dl className="space-y-1.5 text-sm">
              {reasons.map((verdict) => (
                <div key={verdict} className="flex justify-between gap-4">
                  <dt>{VERDICT_LABELS[verdict]}</dt>
                  <dd className="font-mono">{counts[verdict]}</dd>
                </div>
              ))}
            </dl>
          )}
        </div>
      </div>

      <nav aria-label="Qué lista ver" className="mt-8">
        <ul className="inline-flex flex-wrap gap-1 rounded-lg border border-line p-1">
          {[
            { excluded: false, label: `Cumplen (${matched})` },
            { excluded: true, label: `Se quedan fuera (${everything - matched})` },
          ].map(({ excluded, label }) => (
            <li key={label}>
              <Link
                href={href({ excluded, page: 1 })}
                scroll={false}
                aria-current={excluded === view.excluded ? "true" : undefined}
                className={`flex min-h-9 items-center rounded-md px-3 text-sm font-medium ${
                  excluded === view.excluded ? "bg-raised text-ink" : "text-muted hover:text-ink"
                }`}
              >
                {label}
              </Link>
            </li>
          ))}
        </ul>
      </nav>

      {rows.length === 0 ? (
        <p className="mt-6">
          {total > 0
            ? "No hay nada en esta página."
            : view.excluded
              ? "No se queda fuera ninguno."
              : "Ninguno cumplía esos límites en esa fecha. Es un resultado válido: prueba a suavizarlos."}
        </p>
      ) : (
        <Rows result={result} excluded={view.excluded} place={place} />
      )}
      {(view.page > 1 || total > view.page * PAGE_SIZE) && (
        <nav aria-label="Páginas" className="mt-3 flex justify-between text-sm">
          {view.page > 1 ? (
            <Link href={href({ ...view, page: view.page - 1 })} className={link}>
              Anteriores
            </Link>
          ) : (
            <span />
          )}
          {total > view.page * PAGE_SIZE && (
            <Link href={href({ ...view, page: view.page + 1 })} className={link}>
              Siguientes
            </Link>
          )}
        </nav>
      )}
      <p className="mt-4 text-sm text-muted">
        El cierre es el que se pagó ese día. Los cambios, los máximos y el volumen medio están
        ajustados por los splits en vigor entonces; los dividendos no se descuentan.
      </p>
    </section>
  );
}

function Rows({
  result: { definition, rows },
  excluded,
  place,
}: {
  result: ScreenerResult;
  excluded: boolean;
  place: { datos: string; fecha: string; busqueda?: string };
}) {
  // About those left out, only what decided it was recorded.
  const fields = excluded ? definition.criteria.map((c) => c.field) : columns(definition);
  return (
    <div
      className="relative mt-4 overflow-x-auto rounded-xl border border-line"
      role="region"
      aria-label="Tabla de instrumentos"
      tabIndex={0}
    >
      <table className="w-full text-sm">
        <thead className="border-b border-line bg-surface text-muted">
          <tr>
            <th scope="col" className={`${cell} text-left font-medium`}>
              Instrumento
            </th>
            {excluded && (
              <th scope="col" className={`${cell} text-left font-medium`}>
                Motivo
              </th>
            )}
            {fields.map((field) => (
              <th key={field} scope="col" className={`${cell} text-right font-medium`}>
                <abbr title={FIELDS[field].label} className="no-underline">
                  {FIELDS[field].short}
                </abbr>
              </th>
            ))}
          </tr>
        </thead>
        <tbody className="divide-y divide-line">
          {rows.map((row) => (
            <tr key={row.id} className="align-top">
              <th scope="row" className={`${cell} text-left font-normal`}>
                <Link
                  href={marketHref(`/market/symbol/${row.id}`, place)}
                  className="group inline-block"
                >
                  <span className="mr-2 font-mono font-medium text-accent">{row.symbol}</span>
                  <span className="whitespace-nowrap underline-offset-4 group-hover:underline">
                    {row.name}
                  </span>
                </Link>
                <span className="block whitespace-nowrap text-muted">
                  {row.exchange} · {INSTRUMENT_TYPES[row.instrument_type]}
                </span>
                {row.flags.length > 0 && (
                  <span className="mt-1.5 flex flex-wrap gap-1.5">
                    {row.flags.map((flag) => (
                      <Tag key={flag}>{FLAG_LABELS[flag]}</Tag>
                    ))}
                  </span>
                )}
              </th>
              {excluded && <td className={`${cell} min-w-36`}>{VERDICT_LABELS[row.verdict]}</td>}
              {fields.map((field) => (
                <td key={field} className={`${cell} text-right`}>
                  <Value row={row} field={field} />
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function Value({ row, field }: { row: ScreenerRow; field: keyof typeof FIELDS }) {
  const value = row.values[field];
  const missing = row.missing[field];
  if (value !== undefined)
    return (
      <>
        <span className="font-mono whitespace-nowrap">{FIELDS[field].format(Number(value))}</span>
        {field === "market_cap" && row.market_cap_period && (
          <span className="block whitespace-nowrap text-muted">
            a {formatShortDate(row.market_cap_period)}
          </span>
        )}
      </>
    );
  if (missing)
    return (
      <span className="text-muted">
        Sin dato: <span className="inline-block">{MISSING_LABELS[missing]}</span>
      </span>
    );
  return <span className="text-muted">No se miró</span>;
}
