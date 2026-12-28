import type { Metadata } from "next";
import Link from "next/link";
import { MarketTabs } from "@/components/tabs";
import { Card, Notice, PageHeader, Tag } from "@/components/ui";
import { serverApi, unwrap } from "@/lib/api/server";
import { formatDate, formatDateTime, VERDICTS } from "@/lib/labels";
import { textParam } from "@/lib/market";

export const metadata: Metadata = { title: "Calidad de los datos" };

const STATES = {
  ready: "Lista",
  needs_setup: "Falta configurarla",
  not_connected: "Sin conectar",
} as const;
const OUTCOMES = { running: "En marcha", succeeded: "Terminada", failed: "Fallida" } as const;

export default async function QualityPage({ searchParams }: PageProps<"/market/quality">) {
  const params = await searchParams;
  const api = await serverApi();
  const [listed, me] = await Promise.all([api.GET("/api/v1/datasets"), api.GET("/api/v1/me")]);
  const datasets = unwrap(listed);
  const admin = unwrap(me).role === "admin";
  return (
    <>
      <PageHeader title="Calidad de los datos">
        Qué datos hay, qué cubren y qué problemas se han encontrado. Un conjunto con un fallo
        crítico queda bloqueado y no se puede consultar.
      </PageHeader>
      <MarketTabs
        place={{ datos: textParam(params, "datos"), fecha: textParam(params, "fecha") }}
      />
      <div className="space-y-8">
        {!datasets.some((d) => !d.synthetic) && (
          <Notice>
            <strong>Todavía no hay precios reales.</strong> Los precios y las empresas de Mercado
            son inventados. Solo son reales los documentos de la SEC, en su propia sección. Que un
            conjunto sintético pase estas reglas prueba que las reglas funcionan, no que un
            proveedor real vaya a cumplirlas.
          </Notice>
        )}
        <ul className="divide-y divide-line border-y border-line">
          {datasets.map((dataset) => (
            <li key={dataset.snapshot_id}>
              <Link
                href={`/market/quality/${dataset.snapshot_id}`}
                className="group flex flex-wrap items-center justify-between gap-x-6 gap-y-2 py-4"
              >
                <span>
                  <span className="flex flex-wrap items-center gap-2">
                    <span className="font-medium underline-offset-4 group-hover:underline">
                      {dataset.source}
                    </span>
                    {dataset.label && <Tag>{dataset.label}</Tag>}
                  </span>
                  <span className="mt-1 block text-sm text-muted">
                    Versión {dataset.version} · {formatDate(dataset.first_session)} a{" "}
                    {formatDate(dataset.last_session)}
                  </span>
                </span>
                <span
                  className={`text-sm font-medium ${dataset.verdict === "blocked" ? "text-danger" : ""}`}
                >
                  {VERDICTS[dataset.verdict]}
                </span>
              </Link>
            </li>
          ))}
        </ul>
        {admin && <Administration />}
      </div>
    </>
  );
}

async function Administration() {
  const api = await serverApi();
  const [sources, runs] = await Promise.all([
    api.GET("/api/v1/admin/data-sources"),
    api.GET("/api/v1/admin/ingestions", { params: { query: { limit: 20 } } }),
  ]);
  const ingestions = unwrap(runs);
  return (
    <>
      <Card>
        <h2 className="text-lg">Fuentes</h2>
        <p className="mt-1 text-sm text-muted">Solo lo ve la administración.</p>
        <ul className="mt-3 divide-y divide-line">
          {unwrap(sources).map((source) => (
            <li key={source.id} className="py-3">
              <p className="flex flex-wrap items-center gap-2 font-medium">
                {source.name}
                <Tag>{STATES[source.state]}</Tag>
                {source.synthetic && <Tag>SINTÉTICO/DEMO</Tag>}
              </p>
              <p className="mt-1 text-sm text-muted">
                {source.cost}. {source.rights}
              </p>
              {source.blockers.length > 0 && (
                <ul className="mt-1 list-disc pl-5 text-sm">
                  {source.blockers.map((blocker) => (
                    <li key={blocker}>{blocker}</li>
                  ))}
                </ul>
              )}
            </li>
          ))}
        </ul>
      </Card>
      <Card>
        <h2 className="text-lg">Últimas ingestas</h2>
        {ingestions.length === 0 ? (
          <p className="mt-3 text-sm text-muted">Ninguna.</p>
        ) : (
          <ul className="mt-3 divide-y divide-line">
            {ingestions.map((run) => (
              <li key={run.id} className="flex flex-wrap justify-between gap-x-6 py-3 text-sm">
                <span>
                  <span className="font-mono">{run.adapter}</span> ·{" "}
                  {formatDateTime(run.started_at)}
                </span>
                <span>
                  {OUTCOMES[run.status]}
                  {run.error_code && <span className="font-mono"> ({run.error_code})</span>}
                </span>
              </li>
            ))}
          </ul>
        )}
      </Card>
    </>
  );
}
