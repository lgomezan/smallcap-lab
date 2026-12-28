import type { Metadata } from "next";
import Link from "next/link";
import { Breadcrumbs } from "@/components/academy/breadcrumbs";
import { AsOfControl, DatasetWarning, NoDatasets, SourceCard } from "@/components/market/as-of";
import { KnownEvents, KnownFacts, SymbolHistory } from "@/components/market/known";
import { PriceChart } from "@/components/market/price-chart";
import { Card, FormError, Notice, PageHeader, Tag } from "@/components/ui";
import { marketContext } from "@/lib/api/market";
import { serverApi, unwrap } from "@/lib/api/server";
import { errorMessage } from "@/lib/api/errors";
import type { Instrument, PriceBasis } from "@/lib/api/types";
import { describeAction, formatDate, INSTRUMENT_TYPES, LISTING_LABELS } from "@/lib/labels";
import {
  marketHref,
  monthsBefore,
  PERIOD_LABELS,
  PERIODS,
  readBasis,
  readPeriod,
  type Period,
} from "@/lib/market";

// Neither the ticker nor the name: the tab keeps its title when the date changes.
export const metadata: Metadata = { title: "Ficha histórica" };

const BASIS: Record<PriceBasis, { label: string; param: string | undefined; text: string }> = {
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

/** The last day worth drawing: after a delisting there is nothing more to see. */
function chartEnd({ instrument, actions }: Instrument, day: string): string {
  if (instrument.status !== "delisted") return day;
  const left = actions.find((action) => action.action_type === "delisting");
  return left && left.effective_on < day ? left.effective_on : day;
}

export default async function InstrumentPage({
  params,
  searchParams,
}: PageProps<"/market/symbol/[id]">) {
  const [{ id }, search] = await Promise.all([params, searchParams]);
  const context = await marketContext(search);
  if (!context) return <NoDatasets />;

  const { dataset, moment, query } = context;
  const period = readPeriod(search);
  const basis = readBasis(search);
  const path = `/market/symbol/${id}`;
  const place = { datos: dataset.source_id, fecha: moment.day };
  const view = { periodo: period === "6m" ? undefined : period, precio: BASIS[basis].param };
  const api = await serverApi();
  const found = await api.GET("/api/v1/market/instruments/{instrument_id}", {
    params: { path: { instrument_id: id }, query },
  });
  const crumbs = (
    <Breadcrumbs items={[{ href: marketHref("/market", place), label: "Mercado histórico" }]} />
  );
  const control = <AsOfControl context={context} path={path} keep={view} />;

  if (found.response.status === 404)
    return (
      <>
        {crumbs}
        <PageHeader title="Sin datos en esa fecha">
          El {formatDate(moment.day)} no había ningún instrumento con ese identificador en este
          conjunto de datos.
        </PageHeader>
        {control}
      </>
    );

  const profile = unwrap(found);
  const { instrument } = profile;
  const end = chartEnd(profile, moment.day);
  const prices = await api.GET("/api/v1/market/instruments/{instrument_id}/bars", {
    params: {
      path: { instrument_id: id },
      query: {
        ...query,
        from: monthsBefore(end, PERIODS[period]),
        to: end,
        price_basis: basis,
      },
    },
  });
  const damaged = prices.response.status === 503;
  const bars = damaged ? null : unwrap(prices);
  const marks = profile.actions
    .filter(
      (a) => a.action_type === "split" && bars?.bars.some((b) => b.session_date < a.effective_on),
    )
    .map((a) => ({ day: a.effective_on, label: describeAction(a) }));

  return (
    <>
      {crumbs}
      <header className="mb-6">
        <h1 className="text-3xl sm:text-4xl">
          <span className="mr-3 font-mono text-accent">{instrument.symbol}</span>
          {instrument.name}
        </h1>
        <p className="mt-3 flex flex-wrap gap-2">
          {dataset.label && <Tag>{dataset.label}</Tag>}
          <Tag>{LISTING_LABELS[instrument.status]}</Tag>
          <Tag>{instrument.exchange}</Tag>
          <Tag>{INSTRUMENT_TYPES[instrument.instrument_type]}</Tag>
        </p>
      </header>
      <div className="space-y-5">
        <DatasetWarning dataset={dataset} />
        {control}

        <section aria-labelledby="precios" className="pt-5">
          <h2 id="precios" className="text-xl">
            Precios diarios
          </h2>
          <div className="mt-3 flex flex-wrap gap-x-8 gap-y-3">
            <Choices
              label="Periodo"
              options={(Object.keys(PERIODS) as Period[]).map((key) => ({
                label: PERIOD_LABELS[key],
                active: key === period,
                href: marketHref(path, { ...place, ...view, periodo: key }),
              }))}
            />
            <Choices
              label="Precio"
              options={(Object.keys(BASIS) as PriceBasis[]).map((key) => ({
                label: BASIS[key].label,
                active: key === basis,
                href: marketHref(path, { ...place, ...view, precio: BASIS[key].param }),
              }))}
            />
          </div>
          <p className="mt-3 mb-4 max-w-prose text-sm text-muted">
            {BASIS[basis].text}{" "}
            <Link href="/glossary/precio-ajustado" className="underline underline-offset-4">
              Qué es un precio ajustado
            </Link>
          </p>
          {damaged && <FormError message={errorMessage(prices.error)} />}
          {bars &&
            (bars.bars.length > 0 ? (
              <PriceChart
                key={`${moment.day} ${period} ${basis}`}
                title={`${instrument.symbol} · ${PERIOD_LABELS[period]} · ${BASIS[basis].label.toLowerCase()}`}
                label={dataset.label}
                data={{
                  bars: bars.bars,
                  absences: bars.absences,
                  price_basis: bars.price_basis,
                }}
                marks={marks}
              />
            ) : (
              <Notice>No hay ningún precio en este periodo. Prueba con uno más largo.</Notice>
            ))}
        </section>

        <div className="grid items-start gap-5 pt-5 lg:grid-cols-2">
          <Card>
            <KnownFacts profile={profile} day={moment.day} />
          </Card>
          <div className="space-y-5">
            <Card>
              <KnownEvents actions={profile.actions} day={moment.day} />
            </Card>
            <Card>
              <SymbolHistory id={instrument.id} symbols={profile.symbols} />
            </Card>
          </div>
        </div>
        <Card>
          <h2 className="mb-4 text-lg">De dónde salen los datos</h2>
          <SourceCard dataset={dataset} basis={BASIS[basis].text} />
        </Card>
      </div>
    </>
  );
}

function Choices({
  label,
  options,
}: {
  label: string;
  options: { label: string; active: boolean; href: string }[];
}) {
  return (
    <nav aria-label={label}>
      <ul className="flex flex-wrap gap-1 rounded-lg border border-line p-1">
        {options.map((option) => (
          <li key={option.label}>
            <Link
              href={option.href}
              scroll={false}
              aria-current={option.active ? "true" : undefined}
              className={`flex min-h-9 items-center rounded-md px-3 text-sm font-medium ${
                option.active ? "bg-raised text-ink" : "text-muted hover:text-ink"
              }`}
            >
              {option.label}
            </Link>
          </li>
        ))}
      </ul>
    </nav>
  );
}
