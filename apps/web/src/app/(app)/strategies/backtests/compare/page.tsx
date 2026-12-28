import type { Metadata } from "next";
import Link from "next/link";
import { Breadcrumbs } from "@/components/academy/breadcrumbs";
import { RuleChanges } from "@/components/strategy/rules";
import { buttonClass, Card, PageHeader, Tag } from "@/components/ui";
import { serverApi, unwrap } from "@/lib/api/server";
import { chosenRuns, DEMO, formatMetric, MAX_COMPARED, runName } from "@/lib/backtest";
import { formatShortDate } from "@/lib/labels";

export const metadata: Metadata = { title: "Comparar backtests" };

const cell = "px-3 py-3 align-top first:pl-0 last:pr-0";

export default async function ComparePage({
  searchParams,
}: PageProps<"/strategies/backtests/compare">) {
  const run = chosenRuns((await searchParams).run);
  const crumbs = <Breadcrumbs items={[{ href: "/strategies", label: "Estrategias" }]} />;
  if (run.length < 2 || run.length > MAX_COMPARED)
    return (
      <>
        {crumbs}
        <PageHeader title="Comparar backtests">
          Marca entre 2 y {MAX_COMPARED} backtests en la página de una estrategia. Has marcado{" "}
          {run.length}.
        </PageHeader>
        <Link href="/strategies" className={buttonClass()}>
          Ir a Estrategias
        </Link>
      </>
    );
  const api = await serverApi();
  const { label, warnings, runs, differences } = unwrap(
    await api.GET("/api/v1/backtests/compare", { params: { query: { run } } }),
  );
  const names = runs[0]?.metrics ?? [];
  const query = run.map((id) => `run=${id}`).join("&");

  return (
    <>
      {crumbs}
      <PageHeader title="Comparar backtests">En el orden de la lista. No hay ganador.</PageHeader>
      <div className="space-y-5">
        {label && <Tag>{DEMO}</Tag>}
        <ul className="space-y-2 rounded-lg bg-accent-soft p-4 text-sm">
          {warnings.map((warning) => (
            <li key={warning}>{warning}</li>
          ))}
        </ul>
        <Card>
          <h2 className="mb-4 text-xl">Resultados</h2>
          <div
            tabIndex={0}
            role="region"
            aria-label="Resultados comparados"
            className="overflow-x-auto"
          >
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-line-strong text-left">
                  <th scope="col" className={`${cell} font-medium`}>
                    Medida
                  </th>
                  {runs.map((one, index) => (
                    <th key={one.run.id} scope="col" className={`${cell} min-w-44 font-normal`}>
                      <Link
                        href={`/strategies/backtests/${one.run.id}`}
                        className="font-medium underline underline-offset-4"
                      >
                        {index + 1}. {one.run.title}
                      </Link>
                      <span className="mt-1 block text-muted">{runName(one.run)}</span>
                      <span className="mt-1 block text-muted">
                        {formatShortDate(one.start)} a {formatShortDate(one.end)}
                      </span>
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-line">
                {names.map(({ key, label: name }) => (
                  <tr key={key}>
                    <th scope="row" className={`${cell} text-left font-normal`}>
                      {name}
                    </th>
                    {runs.map((one) => {
                      const metric = one.metrics?.find((found) => found.key === key);
                      return (
                        <td key={one.run.id} className={`${cell} font-mono whitespace-nowrap`}>
                          {metric ? formatMetric(metric) : "N/A"}
                        </td>
                      );
                    })}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <a
            href={`/api/v1/backtests/compare/export.csv?${query}`}
            download
            className={`${buttonClass("secondary")} mt-5`}
          >
            Descargar la tabla (CSV)
          </a>
        </Card>
        {differences.map((one, index) => (
          <Card key={one.run_id}>
            <h2 className="mb-1 text-xl">Reglas: del 1 al {index + 2}</h2>
            <p className="mb-4 text-sm text-muted">
              «Antes» es el backtest 1 y «Ahora», el {index + 2}.
            </p>
            <RuleChanges changes={one.changes} />
          </Card>
        ))}
      </div>
    </>
  );
}
