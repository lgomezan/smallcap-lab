import { CalendarClock, ChevronLeft, ChevronRight, TriangleAlert } from "lucide-react";
import Form from "next/form";
import Link from "next/link";
import type { ReactNode } from "react";
import { buttonClass, Notice, Tag } from "@/components/ui";
import type { MarketContext } from "@/lib/api/market";
import type { Dataset } from "@/lib/api/types";
import { formatDate, formatNewYork } from "@/lib/labels";
import { marketHref, type Query } from "@/lib/market";

/** What the data are and what they leave out. Above any figure, never folded. */
export function DatasetWarning({
  dataset,
}: {
  dataset: Pick<Dataset, "synthetic" | "universe_complete">;
}) {
  return (
    <aside
      aria-label="Aviso sobre los datos"
      className="flex gap-3 rounded-lg border border-accent bg-accent-soft p-4 text-sm"
    >
      <TriangleAlert aria-hidden className="mt-0.5 size-4 shrink-0 text-accent" />
      <div className="space-y-1.5">
        {dataset.synthetic && (
          <p>
            <strong className="mr-2 font-mono">SINTÉTICO/DEMO</strong>
            Empresas, precios y eventos inventados. No sirven para decidir ninguna inversión.
          </p>
        )}
        <p>
          {dataset.universe_complete ? (
            <>
              Incluye también las empresas{dataset.synthetic && " inventadas"} que dejaron de
              cotizar.
            </>
          ) : (
            <>
              <strong>Cobertura parcial:</strong> pueden faltar empresas que dejaron de cotizar, y
              eso hace que el pasado parezca mejor de lo que fue (
              <Link
                href="/glossary/sesgo-de-supervivencia"
                className="underline underline-offset-4"
              >
                sesgo de supervivencia
              </Link>
              ).
            </>
          )}{" "}
          Un precio por sesión, al cierre: nada es en tiempo real.
        </p>
      </div>
    </aside>
  );
}

/** The date in force and the way to change it. A plain form: it works from the first moment. */
export function AsOfControl({
  context: { datasets, dataset, moment, moved },
  path,
  keep,
  fields,
  submit = "Ver esa fecha",
  children,
}: {
  context: MarketContext;
  path: string;
  /** Other choices in the address that a change of date must not lose. */
  keep: Record<string, string | undefined>;
  /** Already in the form as `children`; the links to other sessions need them too. */
  fields?: Query;
  submit?: string;
  children?: ReactNode;
}) {
  const others = { ...keep, datos: dataset.source_id };
  const step = (day: string | null | undefined) =>
    day && day >= dataset.first_session && day <= dataset.last_session
      ? marketHref(path, { ...others, ...fields, fecha: day })
      : null;
  const previous = step(moment.previous_session);
  const next = step(moment.next_session);
  return (
    <section
      aria-label="Fecha de la consulta"
      className="rounded-xl border border-line bg-surface p-4 sm:p-5"
    >
      <p className="flex items-start gap-3">
        <CalendarClock aria-hidden className="mt-0.5 size-5 shrink-0 text-accent" />
        <span>
          Ves lo que se sabía el <strong data-testid="as-of">{formatNewYork(moment.as_of)}</strong>.
          Lo posterior no se muestra.
        </span>
      </p>
      {!moment.is_session && (
        <p className="mt-2 text-sm text-muted">
          Ese día la bolsa no abrió.
          {moment.last_session && ` La última sesión es la del ${formatDate(moment.last_session)}.`}
        </p>
      )}
      {moved && (
        <p role="status" className="mt-2 text-sm">
          La fecha pedida no es válida o está fuera de los datos, así que se muestra la más cercana.
        </p>
      )}
      <Form action={path} className="mt-4 flex flex-wrap items-end gap-3">
        {Object.entries(keep).map(
          ([name, value]) => value && <input key={name} type="hidden" name={name} value={value} />,
        )}
        <div>
          <label htmlFor="fecha" className="mb-1.5 block text-sm font-medium">
            Fecha
          </label>
          <input
            key={moment.day}
            id="fecha"
            name="fecha"
            type="date"
            required
            defaultValue={moment.day}
            min={dataset.first_session}
            max={dataset.last_session}
            className="min-h-11 rounded-lg border border-line-strong bg-bg px-3 font-mono"
          />
        </div>
        {datasets.length > 1 ? (
          <div className="min-w-0">
            <label htmlFor="datos" className="mb-1.5 block text-sm font-medium">
              Conjunto de datos
            </label>
            <select
              key={dataset.source_id}
              id="datos"
              name="datos"
              defaultValue={dataset.source_id}
              className="min-h-11 w-full rounded-lg border border-line-strong bg-bg px-3"
            >
              {datasets.map((option) => (
                <option key={option.source_id} value={option.source_id}>
                  {option.source}
                </option>
              ))}
            </select>
          </div>
        ) : (
          <input type="hidden" name="datos" value={dataset.source_id} />
        )}
        {children}
        <button type="submit" className={buttonClass()}>
          {submit}
        </button>
      </Form>
      <nav
        aria-label="Cambiar de sesión"
        className="mt-3 flex flex-wrap gap-x-6 text-sm font-medium"
      >
        {previous && (
          <Link
            href={previous}
            className="inline-flex min-h-11 items-center gap-1 underline underline-offset-4"
          >
            <ChevronLeft aria-hidden className="size-4" />
            Sesión anterior
          </Link>
        )}
        {next && (
          <Link
            href={next}
            className="inline-flex min-h-11 items-center gap-1 underline underline-offset-4"
          >
            Sesión siguiente
            <ChevronRight aria-hidden className="size-4" />
          </Link>
        )}
      </nav>
    </section>
  );
}

export function NoDatasets() {
  return (
    <Notice>
      Todavía no hay ningún conjunto de datos que se pueda consultar. Los datos de demostración se
      preparan al arrancar la aplicación con <code className="font-mono">scripts/dev</code>.
    </Notice>
  );
}

/** Where the figures on the page come from and what was done to them. */
export function SourceCard({ dataset, basis }: Pick<MarketContext, "dataset"> & { basis: string }) {
  const rows: [string, ReactNode][] = [
    [
      "Fuente",
      <span key="source" className="flex flex-wrap items-center gap-2">
        {dataset.source}
        {dataset.label && <Tag>{dataset.label}</Tag>}
      </span>,
    ],
    [
      "Versión",
      <span key="version" className="font-mono break-all">
        {dataset.version}
      </span>,
    ],
    ["Periodo", `${formatDate(dataset.first_session)} a ${formatDate(dataset.last_session)}`],
    ["Tratamiento", basis],
    ["Derechos", dataset.rights],
    ["Incorporado", formatDate(dataset.ingested_at)],
    [
      "Calidad",
      dataset.verdict === "passed" ? "Apto, sin avisos" : "Apto, con avisos en algunos registros",
    ],
    [
      "Huella",
      <span key="hash" className="font-mono break-all">
        {dataset.checksum.slice(0, 16)}…
      </span>,
    ],
  ];
  return (
    <dl className="grid gap-x-8 gap-y-3 text-sm sm:grid-cols-[auto_1fr]">
      {rows.map(([label, value]) => (
        <div key={label} className="sm:contents">
          <dt className="text-muted">{label}</dt>
          <dd>{value}</dd>
        </div>
      ))}
    </dl>
  );
}
