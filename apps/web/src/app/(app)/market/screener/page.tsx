import type { Metadata } from "next";
import Link from "next/link";
import { AsOfControl, DatasetWarning, NoDatasets, SourceCard } from "@/components/market/as-of";
import { SaveSearch } from "@/components/screener/actions";
import { Filters } from "@/components/screener/filters";
import { Outcome, readView, viewQuery, type View } from "@/components/screener/outcome";
import { MarketTabs } from "@/components/tabs";
import { Card, FormError, Notice, PageHeader } from "@/components/ui";
import { errorMessage } from "@/lib/api/errors";
import { marketContext } from "@/lib/api/market";
import { serverApi, unwrap } from "@/lib/api/server";
import { formatDate, formatNewYork } from "@/lib/labels";
import { marketHref } from "@/lib/market";
import { EXAMPLES, formQuery, readForm } from "@/lib/screener";

export const metadata: Metadata = { title: "Screener histórico" };

const PATH = "/market/screener";

export default async function ScreenerPage({ searchParams }: PageProps<"/market/screener">) {
  const params = await searchParams;
  const context = await marketContext(params);
  const header = (
    <PageHeader title="Screener histórico">
      Busca qué empresas cumplían unos límites en un día del pasado, con lo que se sabía entonces.
      Sirve para investigar: no es una recomendación.
    </PageHeader>
  );
  if (!context)
    return (
      <>
        {header}
        <NoDatasets />
      </>
    );

  const { dataset, moment, query } = context;
  const place = { datos: dataset.source_id, fecha: moment.day };
  const form = readForm(params);
  const view = readView(params);
  const fields = { ...formQuery(form.definition), ...form.typed };
  const request = { ...query, definition: form.definition };
  const ready = form.errors.length === 0 && form.definition.criteria.length > 0;
  const api = await serverApi();
  const [answer, saved] = await Promise.all([
    ready
      ? api.POST("/api/v1/screeners/preview", {
          params: { query: viewQuery(view) },
          body: request,
          headers: { "X-SCL-Request": "1" },
        })
      : null,
    api.GET("/api/v1/screeners/runs"),
  ]);
  const runs = unwrap(saved);
  const rejected = answer && [409, 422, 503].includes(answer.response.status);
  const result = answer && !rejected ? unwrap(answer) : null;
  const href = ({ excluded, page }: View) =>
    marketHref(PATH, {
      ...place,
      ...fields,
      ver: excluded ? "excluidas" : undefined,
      pagina: page > 1 ? String(page) : undefined,
    });
  const link = "inline-flex min-h-11 items-center underline underline-offset-4";

  return (
    <>
      {header}
      <MarketTabs place={place} />
      <div className="space-y-5">
        <DatasetWarning dataset={dataset} />
        <AsOfControl
          key={href({ excluded: false, page: 1 })}
          context={context}
          path={PATH}
          keep={{}}
          fields={fields}
          submit="Buscar"
        >
          <Filters form={form} folded={ready} />
        </AsOfControl>
        <FormError
          message={form.errors.join(" ") || (rejected ? errorMessage(answer.error) : null)}
        />
        {form.errors.length === 0 && !ready && (
          <Notice>
            <p>Pon al menos un límite y pulsa Buscar, o empieza con un ejemplo:</p>
            <ul className="mt-1 flex flex-wrap gap-x-6">
              {EXAMPLES.map((example) => (
                <li key={example.label}>
                  <Link href={marketHref(PATH, { ...place, ...example.params })} className={link}>
                    {example.label}
                  </Link>
                </li>
              ))}
            </ul>
          </Notice>
        )}
      </div>

      {result && (
        <>
          <Outcome result={result} view={view} href={href} place={place} />
          <Card className="mt-8">
            <h2 className="mb-2 text-lg">Guardar esta búsqueda</h2>
            <p className="mb-4 max-w-prose text-sm text-muted">
              Se guardan la fecha, los límites, la versión de los datos y la lista completa, con las
              que se quedan fuera. Solo la ves tú y ya no cambia.
            </p>
            <SaveSearch key={result.result_sha256} request={request} />
          </Card>
        </>
      )}

      <section aria-labelledby="guardadas" className="mt-10">
        <h2 id="guardadas" className="text-xl">
          Búsquedas guardadas
        </h2>
        {runs.length === 0 ? (
          <p className="mt-3 text-sm text-muted">Todavía no has guardado ninguna.</p>
        ) : (
          <ul className="mt-4 divide-y divide-line border-y border-line">
            {runs.map((run) => (
              <li key={run.id}>
                <Link
                  href={`${PATH}/runs/${run.id}`}
                  className="group flex flex-wrap justify-between gap-x-6 gap-y-1 py-3"
                >
                  <span className="min-w-0 break-words underline-offset-4 group-hover:underline">
                    {run.name}
                  </span>
                  <span className="text-sm text-muted">
                    {formatNewYork(run.as_of)} ·{" "}
                    {run.matched === 1 ? "1 cumple" : `${run.matched} cumplen`} · guardada el{" "}
                    {formatDate(run.created_at)}
                    {run.dataset.label && ` · ${run.dataset.label}`}
                  </span>
                </Link>
              </li>
            ))}
          </ul>
        )}
      </section>

      <Card className="mt-10">
        <h2 className="mb-4 text-lg">De dónde salen los datos</h2>
        <SourceCard
          dataset={dataset}
          basis="Cierre sin ajustar; cambios, máximos y volumen medio, ajustados por splits"
        />
      </Card>
    </>
  );
}
