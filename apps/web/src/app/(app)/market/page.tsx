import type { Metadata } from "next";
import Link from "next/link";
import { AsOfControl, DatasetWarning, NoDatasets, SourceCard } from "@/components/market/as-of";
import { MarketTabs } from "@/components/tabs";
import { Card, PageHeader, Tag } from "@/components/ui";
import { marketContext } from "@/lib/api/market";
import { serverApi, unwrap } from "@/lib/api/server";
import { INSTRUMENT_TYPES, LISTING_LABELS } from "@/lib/labels";
import { marketHref, textParam } from "@/lib/market";

export const metadata: Metadata = { title: "Mercado histórico" };

const PAGE_SIZE = 30;

export default async function MarketPage({ searchParams }: PageProps<"/market">) {
  const params = await searchParams;
  const context = await marketContext(params);
  const header = (
    <PageHeader title="Mercado histórico">
      Elige un día del pasado y busca una empresa. Verás solo lo que se podía saber entonces.
    </PageHeader>
  );
  if (!context)
    return (
      <>
        {header}
        <NoDatasets />
      </>
    );

  const { dataset, moment } = context;
  const place = { datos: dataset.source_id, fecha: moment.day };
  const query = textParam(params, "q").slice(0, 80);
  const requested = Number(textParam(params, "pagina"));
  const page = Number.isInteger(requested) && requested >= 1 && requested <= 1000 ? requested : 1;
  const { items, total, universe } = unwrap(
    await (
      await serverApi()
    ).GET("/api/v1/market/instruments", {
      params: {
        query: { ...context.query, query, limit: PAGE_SIZE, offset: (page - 1) * PAGE_SIZE },
      },
    }),
  );
  const pageHref = (number: number) =>
    marketHref("/market", { ...place, q: query, pagina: number > 1 ? String(number) : undefined });
  const link = "inline-flex min-h-11 items-center font-medium underline underline-offset-4";

  return (
    <>
      {header}
      <MarketTabs place={place} />
      <div className="space-y-5">
        <DatasetWarning dataset={dataset} />
        <AsOfControl context={context} path="/market" keep={{}} fields={{ q: query }}>
          <div className="min-w-0 flex-1 basis-56">
            <label htmlFor="q" className="mb-1.5 block text-sm font-medium">
              Ticker o nombre
            </label>
            <input
              key={query}
              id="q"
              name="q"
              type="search"
              maxLength={80}
              defaultValue={query}
              placeholder="Vacío para ver todas"
              className="min-h-11 w-full rounded-lg border border-line-strong bg-bg px-3 placeholder:text-muted"
            />
          </div>
        </AsOfControl>
      </div>

      <section aria-labelledby="resultados" className="mt-10">
        <h2 id="resultados" className="text-xl">
          {query ? `Resultados para «${query}»` : "Empresas y fondos"}
        </h2>
        <p role="status" className="mt-2 text-sm text-muted">
          {query && `${total} ${total === 1 ? "coincidencia" : "coincidencias"}. `}
          En esa fecha: {universe.listed} cotizaban, {universe.suspended} estaban suspendidas y{" "}
          {universe.delisted} ya no cotizaban.
        </p>
        {items.length === 0 ? (
          <p className="mt-6">
            {total > 0
              ? "No hay nada en esta página."
              : "No había ninguna empresa con ese ticker o nombre en esa fecha."}
          </p>
        ) : (
          <ul className="mt-4 divide-y divide-line border-y border-line">
            {items.map((item) => (
              <li key={item.id}>
                <Link
                  href={marketHref(`/market/symbol/${item.id}`, place)}
                  className="group flex flex-wrap items-center gap-x-4 gap-y-1 py-3"
                >
                  <span className="w-16 font-mono font-medium text-accent">{item.symbol}</span>
                  <span className="min-w-0 flex-1 basis-48">
                    <span className="underline-offset-4 group-hover:underline">{item.name}</span>
                    {item.former_symbols.length > 0 && (
                      <span className="block text-sm text-muted">
                        Antes: {item.former_symbols.join(", ")}
                      </span>
                    )}
                  </span>
                  <span className="text-sm text-muted">
                    {item.exchange} · {INSTRUMENT_TYPES[item.instrument_type]}
                  </span>
                  {item.status !== "listed" && <Tag>{LISTING_LABELS[item.status]}</Tag>}
                </Link>
              </li>
            ))}
          </ul>
        )}
        {(page > 1 || total > page * PAGE_SIZE) && (
          <nav aria-label="Páginas" className="mt-4 flex justify-between text-sm">
            {page > 1 ? (
              <Link href={pageHref(page - 1)} className={link}>
                Anteriores
              </Link>
            ) : (
              <span />
            )}
            {total > page * PAGE_SIZE && (
              <Link href={pageHref(page + 1)} className={link}>
                Siguientes
              </Link>
            )}
          </nav>
        )}
      </section>

      <Card className="mt-10">
        <h2 className="mb-4 text-lg">De dónde salen los datos</h2>
        <SourceCard dataset={dataset} basis="Precios de cada sesión, sin ajustar" />
      </Card>
    </>
  );
}
