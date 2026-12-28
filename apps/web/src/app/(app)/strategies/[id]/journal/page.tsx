import type { Metadata } from "next";
import Link from "next/link";
import { Breadcrumbs } from "@/components/academy/breadcrumbs";
import { JournalForm } from "@/components/backtest/journal-form";
import { Card, PageHeader } from "@/components/ui";
import { serverApi, unwrap } from "@/lib/api/server";
import { isActive, runName } from "@/lib/backtest";
import { formatDateTime } from "@/lib/labels";
import { textParam } from "@/lib/market";

export const metadata: Metadata = { title: "Diario de experimentos" };

export default async function JournalPage({
  params,
  searchParams,
}: PageProps<"/strategies/[id]/journal">) {
  const [{ id }, search] = await Promise.all([params, searchParams]);
  const api = await serverApi();
  const query = { strategy_id: id };
  const [strategy, runs, entries] = await Promise.all([
    api.GET("/api/v1/strategies/{strategy_id}", { params: { path: query } }).then(unwrap),
    api.GET("/api/v1/backtests", { params: { query } }).then(unwrap),
    api.GET("/api/v1/backtests/journal", { params: { query } }).then(unwrap),
  ]);
  return (
    <>
      <Breadcrumbs
        items={[
          { href: "/strategies", label: "Estrategias" },
          { href: `/strategies/${id}`, label: strategy.title },
        ]}
      />
      <PageHeader title="Diario de experimentos">
        Para acordarte de lo que probaste, también de lo que no funcionó. Lo guardado no se cambia:
        si te equivocas, añade otra entrada.
      </PageHeader>
      <div className="space-y-5">
        <Card>
          <h2 className="mb-5 text-xl">Entrada nueva</h2>
          <JournalForm
            strategy={id}
            version={strategy.versions}
            chosen={textParam(search, "backtest")}
            runs={runs
              .filter((run) => !isActive(run.status))
              .map((run) => ({
                id: run.id,
                version: run.version,
                name: `${runName(run)} · ${formatDateTime(run.created_at)}`,
              }))}
          />
        </Card>
        <section aria-labelledby="entradas">
          <h2 id="entradas" className="mb-4 text-xl">
            Entradas
          </h2>
          {entries.length === 0 && <p className="text-sm text-muted">Todavía no hay ninguna.</p>}
          <ol className="space-y-5">
            {entries.map((entry) => (
              <li key={entry.id}>
                <Card>
                  <h3 className="font-medium">
                    {formatDateTime(entry.created_at)} · Versión {entry.version}
                  </h3>
                  <dl className="mt-3 space-y-3 text-sm">
                    {(
                      [
                        ["Resultado", entry.observed],
                        ["Qué quería saber", entry.reason],
                        ["Qué he aprendido", entry.lesson],
                        ["Siguiente prueba", entry.next_test],
                      ] as const
                    ).map(
                      ([label, text]) =>
                        text && (
                          <div key={label}>
                            <dt className="text-muted">{label}</dt>
                            <dd className="break-words whitespace-pre-wrap">{text}</dd>
                          </div>
                        ),
                    )}
                  </dl>
                  {entry.run_id && (
                    <Link
                      href={`/strategies/backtests/${entry.run_id}`}
                      className="mt-3 inline-flex min-h-11 items-center text-sm underline underline-offset-4"
                    >
                      Ver el backtest
                    </Link>
                  )}
                  {!entry.run_id && entry.observed && (
                    <p className="mt-3 text-sm text-muted">Borraste ese backtest.</p>
                  )}
                </Card>
              </li>
            ))}
          </ol>
        </section>
      </div>
    </>
  );
}
