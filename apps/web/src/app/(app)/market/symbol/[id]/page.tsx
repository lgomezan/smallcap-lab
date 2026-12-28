import type { Metadata } from "next";
import Link from "next/link";
import { Breadcrumbs } from "@/components/academy/breadcrumbs";
import { AsOfControl, DatasetWarning, NoDatasets, SourceCard } from "@/components/market/as-of";
import { Choices } from "@/components/choices";
import { KnownFacts, SymbolHistory } from "@/components/market/known";
import { PriceChart } from "@/components/market/price-chart";
import { Timeline } from "@/components/market/timeline";
import { OpenCase } from "@/components/research/open-case";
import { Card, FormError, Notice, PageHeader, Tag } from "@/components/ui";
import { marketContext } from "@/lib/api/market";
import { serverApi, unwrap } from "@/lib/api/server";
import { errorMessage } from "@/lib/api/errors";
import type { Instrument, PriceBasis } from "@/lib/api/types";
import { formatDate, INSTRUMENT_TYPES, LISTING_LABELS, PRICE_BASIS } from "@/lib/labels";
import {
  marketHref,
  monthsBefore,
  splitMarks,
  textParam,
  PERIOD_LABELS,
  PERIODS,
  readBasis,
  readPeriod,
  type Period,
} from "@/lib/market";

// Neither the ticker nor the name: the tab keeps its title when the date changes.
export const metadata: Metadata = { title: "Ficha histórica" };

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
  const run = textParam(search, "busqueda"); // the saved search this company was found in
  const path = `/market/symbol/${id}`;
  const place = { datos: dataset.source_id, fecha: moment.day };
  const view = { periodo: period === "6m" ? undefined : period, precio: PRICE_BASIS[basis].param };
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
  const [prices, timeline] = await Promise.all([
    api.GET("/api/v1/market/instruments/{instrument_id}/bars", {
      params: {
        path: { instrument_id: id },
        query: {
          ...query,
          from: monthsBefore(end, PERIODS[period]),
          to: end,
          price_basis: basis,
        },
      },
    }),
    api.GET("/api/v1/market/instruments/{instrument_id}/timeline", {
      params: { path: { instrument_id: id }, query: { ...query, limit: 100 } },
    }),
  ]);
  const damaged = prices.response.status === 503;
  const bars = damaged ? null : unwrap(prices);
  const marks = splitMarks(profile.actions, bars?.bars ?? []);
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
                href: marketHref(path, { ...place, ...view, busqueda: run, periodo: key }),
              }))}
            />
            <Choices
              label="Precio"
              options={(Object.keys(PRICE_BASIS) as PriceBasis[]).map((key) => ({
                label: PRICE_BASIS[key].label,
                active: key === basis,
                href: marketHref(path, {
                  ...place,
                  ...view,
                  busqueda: run,
                  precio: PRICE_BASIS[key].param,
                }),
              }))}
            />
          </div>
          <p className="mt-3 mb-4 max-w-prose text-sm text-muted">
            {PRICE_BASIS[basis].text}{" "}
            <Link href="/glossary/precio-ajustado" className="underline underline-offset-4">
              Qué es un precio ajustado
            </Link>
          </p>
          {damaged && <FormError message={errorMessage(prices.error)} />}
          {bars &&
            (bars.bars.length > 0 ? (
              <PriceChart
                key={`${moment.day} ${period} ${basis}`}
                title={`${instrument.symbol} · ${PERIOD_LABELS[period]} · ${PRICE_BASIS[basis].label.toLowerCase()}`}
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
              <Timeline timeline={unwrap(timeline)} day={moment.day} />
            </Card>
            <Card>
              <SymbolHistory id={instrument.id} symbols={profile.symbols} />
            </Card>
          </div>
        </div>
        <Card>
          <h2 className="text-lg">Seguir esta empresa sesión a sesión</h2>
          <p className="mt-2 mb-4 max-w-prose text-sm text-muted">
            Un caso empieza en esta fecha y revela la sesión siguiente solo cuando tú lo pides.
            Mientras tanto escribes tu hipótesis, y queda apuntado qué habías visto al escribirla.
            {run && " Quedará enlazado con la búsqueda de la que vienes."}
          </p>
          <OpenCase
            key={moment.day}
            request={{ ...query, instrument_id: id, run_id: run || null }}
          />
        </Card>
        <Card>
          <h2 className="mb-4 text-lg">De dónde salen los datos</h2>
          <SourceCard dataset={dataset} basis={PRICE_BASIS[basis].text} />
        </Card>
      </div>
    </>
  );
}
