import type { Metadata } from "next";
import Link from "next/link";
import { Breadcrumbs } from "@/components/academy/breadcrumbs";
import { DatasetWarning } from "@/components/market/as-of";
import { RunActions } from "@/components/screener/actions";
import { Outcome, readView, viewQuery, type View } from "@/components/screener/outcome";
import { buttonClass, Card, FormError, Notice, Tag } from "@/components/ui";
import { errorMessage } from "@/lib/api/errors";
import { serverApi, unwrap } from "@/lib/api/server";
import { formatDateTime, formatList, formatNewYork, INSTRUMENT_TYPES } from "@/lib/labels";
import { marketDay, marketHref } from "@/lib/market";
import { FLAG_LABELS, formQuery } from "@/lib/screener";

export const metadata: Metadata = { title: "Búsqueda guardada" };

export default async function RunPage({
  params,
  searchParams,
}: PageProps<"/market/screener/runs/[id]">) {
  const [{ id }, search] = await Promise.all([params, searchParams]);
  const view = readView(search);
  const api = await serverApi();
  const [found, listed] = await Promise.all([
    api.GET("/api/v1/screeners/runs/{run_id}", {
      params: { path: { run_id: id }, query: viewQuery(view) },
    }),
    api.GET("/api/v1/datasets"),
  ]);
  const crumbs = (
    <Breadcrumbs items={[{ href: "/market/screener", label: "Screener histórico" }]} />
  );
  if (found.response.status === 409)
    return (
      <>
        {crumbs}
        <FormError message={errorMessage(found.error)} />
      </>
    );
  const run = unwrap(found);
  const { definition, dataset } = run;
  const datasets = unwrap(listed);
  const source = datasets.find((d) => d.snapshot_id === dataset.snapshot_id);
  const newest = datasets.findLast(
    (d) => d.source_id === source?.source_id && d.verdict !== "blocked",
  );
  const current = !newest || newest.snapshot_id === dataset.snapshot_id;
  const place = { datos: source?.source_id ?? "", fecha: marketDay(run.as_of) };
  const href = ({ excluded, page }: View) =>
    marketHref(`/market/screener/runs/${id}`, {
      ver: excluded ? "excluidas" : undefined,
      pagina: page > 1 ? String(page) : undefined,
    });
  const facts: [string, string][] = [
    ["Fecha consultada", formatNewYork(run.as_of)],
    ["Guardada", formatDateTime(run.created_at)],
    [
      "Universo",
      `${formatList(definition.instrument_types.map((t) => INSTRUMENT_TYPES[t]))} en ${formatList(definition.exchanges)}`,
    ],
    ...(definition.exclude_flags.length
      ? ([["Sin", formatList(definition.exclude_flags.map((f) => FLAG_LABELS[f]))]] as [
          string,
          string,
        ][])
      : []),
    ["Datos", `${dataset.source}, versión ${dataset.version}`],
    ["Huella de los datos", dataset.checksum],
    ["Huella del resultado", run.result_sha256],
  ];

  return (
    <>
      {crumbs}
      <header className="mb-6">
        <h1 className="text-3xl break-words sm:text-4xl">{run.name}</h1>
        <p className="mt-3 flex flex-wrap gap-2">
          {dataset.label && <Tag>{dataset.label}</Tag>}
          <Tag>Búsqueda guardada</Tag>
        </p>
      </header>
      <div className="space-y-5">
        <DatasetWarning
          dataset={{ synthetic: dataset.synthetic, universe_complete: run.universe_complete }}
        />
        {newest && !current && (
          <Notice>
            Hay una versión más nueva de estos datos. Esta lista sigue como la guardaste, pero las
            fichas y una búsqueda nueva usarán la versión {newest.version}.
          </Notice>
        )}
        <Card>
          <dl className="grid gap-x-8 gap-y-3 text-sm sm:grid-cols-[auto_1fr]">
            {facts.map(([label, value]) => (
              <div key={label} className="sm:contents">
                <dt className="text-muted">{label}</dt>
                <dd className={label.startsWith("Huella") ? "font-mono break-all" : "break-words"}>
                  {value}
                </dd>
              </div>
            ))}
          </dl>
          <div className="mt-6 space-y-3">
            <RunActions id={id} exportAllowed={run.export_allowed} />
            <Link
              href={marketHref("/market/screener", { ...place, ...formQuery(definition) })}
              className={buttonClass()}
            >
              Cambiar los límites
            </Link>
          </div>
        </Card>
      </div>
      <Outcome
        result={run}
        view={view}
        href={href}
        place={current ? { ...place, busqueda: id } : place}
      />
    </>
  );
}
