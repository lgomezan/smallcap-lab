import type { Metadata } from "next";
import { Breadcrumbs } from "@/components/academy/breadcrumbs";
import { SourceCard } from "@/components/market/as-of";
import { BlockDataset } from "@/components/market/block-dataset";
import { Card, FormError, Notice, Tag } from "@/components/ui";
import { serverApi, unwrap } from "@/lib/api/server";
import type { Quality } from "@/lib/api/types";
import {
  ABSENCE_LABELS,
  formatNumber,
  formatPercent,
  RULES,
  SEVERITIES,
  VERDICTS,
} from "@/lib/labels";

export const metadata: Metadata = { title: "Calidad de un conjunto de datos" };

const share = (part: number, whole: number) =>
  whole ? `${formatNumber(part)} de ${formatNumber(whole)} (${formatPercent(part / whole)})` : "0";

export default async function DatasetPage({ params }: PageProps<"/market/quality/[id]">) {
  const { id } = await params;
  const api = await serverApi();
  const [found, me] = await Promise.all([
    api.GET("/api/v1/datasets/{snapshot_id}/quality", { params: { path: { snapshot_id: id } } }),
    api.GET("/api/v1/me"),
  ]);
  const { dataset, checks, coverage } = unwrap(found);
  const admin = unwrap(me).role === "admin";
  const byHand = dataset.block_reason;
  const byRules = checks.some((check) => check.severity === "critical" && check.count > 0);
  return (
    <>
      <Breadcrumbs items={[{ href: "/market/quality", label: "Calidad de los datos" }]} />
      <header className="mb-6">
        <h1 className="text-3xl sm:text-4xl">{dataset.source}</h1>
        <p className="mt-3 flex flex-wrap gap-2">
          {dataset.label && <Tag>{dataset.label}</Tag>}
          <Tag>{VERDICTS[dataset.verdict]}</Tag>
        </p>
      </header>
      <div className="space-y-5">
        {byRules && (
          <FormError message="Bloqueado por fallos críticos: nadie puede consultarlo. Se arregla con una versión corregida, no quitando el aviso." />
        )}
        {byHand && <FormError message={`Bloqueado por la administración: ${byHand}`} />}
        {!dataset.universe_complete && (
          <Notice>
            No está demostrado que incluya las empresas que dejaron de cotizar. Lo que se calcule
            con estos datos puede parecer mejor de lo que fue.
          </Notice>
        )}
        <Card>
          <h2 className="text-lg">Cobertura</h2>
          <Coverage coverage={coverage} />
        </Card>
        <Card>
          <h2 className="text-lg">Reglas</h2>
          <Rules checks={checks} />
        </Card>
        <Card>
          <h2 className="mb-4 text-lg">De dónde salen los datos</h2>
          <SourceCard dataset={dataset} basis="Precios sin ajustar, tal como llegan" />
        </Card>
        {admin && (byHand || !byRules) && (
          <Card>
            <h2 className="mb-4 text-lg">Administración</h2>
            <BlockDataset key={byHand ?? ""} id={id} blocked={!!byHand} />
          </Card>
        )}
      </div>
    </>
  );
}

function Coverage({ coverage }: { coverage: Quality["coverage"] }) {
  const all = coverage.instruments;
  const absent = Object.entries(coverage.bars_absent).filter(
    ([reason, n]) => n > 0 && reason !== "not_listed" && reason !== "delisted",
  );
  // Not `coverage.bars`: repeated or misplaced prices would count as coverage.
  const lacking = absent.reduce((sum, [reason, n]) => sum + (reason === "suspended" ? 0 : n), 0);
  const rows: [string, string][] = [
    ["Instrumentos", formatNumber(all)],
    ["Excluidos de bolsa durante el periodo", formatNumber(coverage.delisted)],
    ["Sesiones", formatNumber(coverage.sessions)],
    [
      "Precios que hay de los que debería haber",
      share(coverage.bars_expected - lacking, coverage.bars_expected),
    ],
    ["Con capitalización en algún momento", share(coverage.with_market_cap, all)],
    ["Con float en algún momento", share(coverage.with_float, all)],
    ["Con cifras publicadas", share(coverage.with_fundamentals, all)],
    ["Splits, dividendos y otros eventos", formatNumber(coverage.corporate_actions)],
    ...absent.map(([reason, n]): [string, string] => [
      `Sin precio: ${ABSENCE_LABELS[reason as keyof typeof ABSENCE_LABELS]}`,
      formatNumber(n),
    ]),
  ];
  return (
    <dl className="mt-3 divide-y divide-line text-sm">
      {rows.map(([label, value]) => (
        <div key={label} className="flex flex-wrap justify-between gap-x-6 py-2.5">
          <dt className="text-muted">{label}</dt>
          <dd className="font-mono">{value}</dd>
        </div>
      ))}
    </dl>
  );
}

function Rules({ checks }: { checks: Quality["checks"] }) {
  const failed = checks.filter((check) => check.count > 0);
  const clean = checks.filter((check) => check.count === 0);
  return (
    <>
      {failed.length === 0 ? (
        <p className="mt-3 text-sm">Ninguna regla ha encontrado nada.</p>
      ) : (
        <ul className="mt-3 divide-y divide-line">
          {failed.map((check) => (
            <li key={check.code} className="py-3">
              <p>
                <span
                  className={`mr-2 text-sm font-medium ${check.severity === "critical" ? "text-danger" : "text-muted"}`}
                >
                  {SEVERITIES[check.severity]}
                </span>
                {RULES[check.code] ?? check.code}: <span className="font-mono">{check.count}</span>
              </p>
              <p className="mt-1 font-mono text-xs break-words text-muted">
                {check.samples.join(" · ")}
                {check.count > check.samples.length && " …"}
              </p>
            </li>
          ))}
        </ul>
      )}
      {clean.length > 0 && (
        <details className="mt-4 text-sm">
          <summary className="cursor-pointer py-2">Reglas sin problemas ({clean.length})</summary>
          <ul className="mt-1 list-disc pl-5 text-muted">
            {clean.map((check) => (
              <li key={check.code}>{RULES[check.code] ?? check.code}</li>
            ))}
          </ul>
        </details>
      )}
    </>
  );
}
