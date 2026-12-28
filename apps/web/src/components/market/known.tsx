import Link from "next/link";
import { Tag } from "@/components/ui";
import type { Fact, Instrument, MarketAction, Metric } from "@/lib/api/types";
import {
  CONFIDENCE_LABELS,
  describeAction,
  formatDate,
  formatNewYork,
  formatNumber,
  METRIC_LABELS,
} from "@/lib/labels";

const METRICS: { metric: Metric; term: string | null }[] = [
  { metric: "market_cap", term: "capitalizacion-bursatil" },
  { metric: "shares_outstanding", term: "acciones-en-circulacion" },
  { metric: "revenue", term: null },
];

const UNKNOWN = "Desconocido en esa fecha";
const amount = (value: string | number, unit: string) =>
  `${formatNumber(Number(value))} ${unit === "USD" ? "USD" : "acciones"}`;

/** When it could be read, which is not always the day it was published. */
function Known({ published_at, available_at }: Pick<Fact, "published_at" | "available_at">) {
  if (!published_at)
    return (
      <>Disponible desde el {formatNewYork(available_at)}. La fuente no dice cuándo se publicó.</>
    );
  if (published_at !== available_at)
    return (
      <>
        Publicado el {formatNewYork(published_at)}; disponible desde el{" "}
        {formatNewYork(available_at)}
      </>
    );
  return <>Publicado el {formatNewYork(published_at)}</>;
}

function Term({ slug, children }: { slug: string | null; children: string }) {
  if (!slug) return children;
  return (
    <Link href={`/glossary/${slug}`} className="underline underline-offset-4">
      {children}
    </Link>
  );
}

/** A number of shares counted before a split cannot be multiplied by a price after it. */
function BeforeSplit({
  counted,
  day,
  actions,
}: {
  counted: string;
  day: string;
  actions: MarketAction[];
}) {
  const split = actions.findLast(
    (a) => a.action_type === "split" && a.effective_on > counted && a.effective_on <= day,
  );
  if (!split) return null;
  return (
    <span className="mt-1 block text-sm">
      Contadas antes del split del {formatDate(split.effective_on)}: no las multipliques por el
      precio actual.
    </span>
  );
}

export function KnownFacts({
  profile: { facts, float_shares, actions },
  day,
}: {
  profile: Instrument;
  day: string;
}) {
  return (
    <>
      <h2 className="text-lg">Datos de la empresa conocidos entonces</h2>
      <p className="mt-2 text-sm text-muted">
        Si algo no se conocía, se dice: nunca se rellena con un dato posterior.
      </p>
      <dl className="mt-4 divide-y divide-line">
        {METRICS.map(({ metric, term }) => {
          // They arrive sorted by period.
          const latest = facts.findLast((fact) => fact.metric === metric);
          return (
            <div key={metric} className="py-3">
              <dt className="text-sm text-muted">
                <Term slug={term}>{METRIC_LABELS[metric]}</Term>
              </dt>
              <dd className="mt-0.5">
                {latest ? (
                  <>
                    <span className="font-mono text-lg">{amount(latest.value, latest.unit)}</span>
                    <span className="block text-sm text-muted">
                      {metric === "revenue" ? "Trimestre cerrado" : "Dato"} el{" "}
                      {formatDate(latest.period_end)}
                      {latest.revision > 1 && " (cifra corregida)"}. <Known {...latest} />
                    </span>
                    {metric === "shares_outstanding" && (
                      <BeforeSplit counted={latest.period_end} day={day} actions={actions} />
                    )}
                  </>
                ) : (
                  UNKNOWN
                )}
              </dd>
            </div>
          );
        })}
        <div className="py-3">
          <dt className="text-sm text-muted">
            <Term slug="float">Float</Term>
          </dt>
          <dd className="mt-0.5">
            {float_shares ? (
              <>
                <span className="font-mono text-lg">{amount(float_shares.shares, "shares")}</span>
                <span className="block text-sm text-muted">
                  Medido el {formatDate(float_shares.observed_on)}, con confianza{" "}
                  {CONFIDENCE_LABELS[float_shares.confidence]}. <Known {...float_shares} />
                </span>
                <BeforeSplit counted={float_shares.observed_on} day={day} actions={actions} />
              </>
            ) : (
              UNKNOWN
            )}
          </dd>
        </div>
      </dl>
    </>
  );
}

export function KnownEvents({ actions, day }: { actions: MarketAction[]; day: string }) {
  return (
    <>
      <h2 className="text-lg">Eventos conocidos</h2>
      {actions.length === 0 ? (
        <p className="mt-3 text-sm text-muted">Ninguno en esa fecha.</p>
      ) : (
        <ul className="mt-3 divide-y divide-line">
          {actions.toReversed().map((action) => (
            <li key={`${action.action_type} ${action.effective_on}`} className="py-3">
              <p className="flex flex-wrap items-center gap-2 font-medium">
                {describeAction(action)}
                {action.effective_on > day && <Tag>Anunciado, aún no en vigor</Tag>}
              </p>
              <p className="mt-1 text-sm text-muted">
                Efectivo el {formatDate(action.effective_on)}. <Known {...action} />
              </p>
            </li>
          ))}
        </ul>
      )}
    </>
  );
}

/** The identifier is the company; the ticker is only the name it had for a while. */
export function SymbolHistory({ id, symbols }: { id: string; symbols: Instrument["symbols"] }) {
  return (
    <>
      <h2 className="text-lg">Tickers y nombres</h2>
      <ul className="mt-3 divide-y divide-line">
        {symbols.toReversed().map((period) => (
          <li key={period.valid_from} className="py-3">
            <span className="mr-3 font-mono font-medium">{period.symbol}</span>
            {period.name} · {period.exchange}
            <span className="block text-sm text-muted">
              Desde el {formatDate(period.valid_from)}
              {period.valid_to ? ` hasta el ${formatDate(period.valid_to)}` : ""}
            </span>
          </li>
        ))}
      </ul>
      <p className="mt-3 text-sm text-muted">
        Un ticker puede cambiar o pasar a otra empresa. Lo que no cambia es el identificador:{" "}
        <span className="font-mono break-all">{id}</span>
      </p>
    </>
  );
}
