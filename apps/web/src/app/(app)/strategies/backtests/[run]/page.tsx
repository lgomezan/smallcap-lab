import type { Metadata } from "next";
import Link from "next/link";
import { Breadcrumbs } from "@/components/academy/breadcrumbs";
import { EquityChart } from "@/components/backtest/equity-chart";
import { FallDetail, Metrics } from "@/components/backtest/metrics";
import { DeleteRun, Progress, RunAgain } from "@/components/backtest/progress";
import { Pages, TradeTable } from "@/components/backtest/tables";
import { buttonClass, Card, Tag } from "@/components/ui";
import { serverApi, unwrap } from "@/lib/api/server";
import type { Backtest, BacktestReport } from "@/lib/api/types";
import {
  DEMO,
  COSTS,
  formatRatio,
  formatUsd,
  isActive,
  MAIN,
  others,
  PARTS,
  pick,
  readPage,
  SCENARIOS,
  STATUSES,
} from "@/lib/backtest";
import { formatNumber, formatShortDate } from "@/lib/labels";
import { textParam } from "@/lib/market";

export const metadata: Metadata = { title: "Backtest" };

const SIZE = 25;

export default async function BacktestPage({
  params,
  searchParams,
}: PageProps<"/strategies/backtests/[run]">) {
  const [{ run: id }, search] = await Promise.all([params, searchParams]);
  const api = await serverApi();
  const run = unwrap(
    await api.GET("/api/v1/backtests/{run_id}", { params: { path: { run_id: id } } }),
  );
  const page = readPage(textParam(search, "pagina"));
  const { report } = run;
  const strategy = `/strategies/${run.strategy_id}?version=${run.version}`;

  return (
    <>
      <Breadcrumbs
        items={[
          { href: "/strategies", label: "Estrategias" },
          { href: strategy, label: run.title },
        ]}
      />
      <header className="mb-6">
        <h1 className="text-3xl break-words sm:text-4xl">Backtest de «{run.title}»</h1>
        <p className="mt-3 flex flex-wrap gap-2">
          {report?.label && <Tag>{DEMO}</Tag>}
          <Tag>{STATUSES[run.status]}</Tag>
          <Tag>{PARTS[run.part]}</Tag>
          <Tag>Versión {run.version}</Tag>
          <Tag>Costes: {SCENARIOS[run.scenario].label.toLowerCase()}</Tag>
        </p>
        {run.change && <p className="mt-3 text-sm">Variante. {run.change.text}</p>}
        <p className="mt-3 text-sm text-muted">
          Del {formatShortDate(run.start)} al {formatShortDate(run.end)}, con{" "}
          {formatUsd(run.initial_cash)}. Slippage del {formatRatio(run.slippage)} y{" "}
          {formatUsd(run.commission)} de comisión por orden.
        </p>
      </header>
      <div className="space-y-5">
        {isActive(run.status) && <Progress run={run} />}
        {(run.status === "failed" || run.status === "cancelled") && <NoResult run={run} />}
        {run.unavailable && (
          <Card>
            <h2 className="text-xl">Resultado cerrado</h2>
            <p className="mt-2 text-sm">
              {run.unavailable} Terminó bien, pero con esos datos sus cifras ya no son de fiar.
            </p>
          </Card>
        )}
        {report && <Report run={run} report={report} page={page} />}
        {!isActive(run.status) && (
          <div className="flex flex-wrap items-start gap-3">
            <Link
              href={`/strategies/${run.strategy_id}/robustness?version=${run.version}`}
              className={buttonClass("secondary")}
            >
              Poner a prueba el resultado
            </Link>
            <Link
              href={`/strategies/${run.strategy_id}/journal?backtest=${run.id}`}
              className={buttonClass("secondary")}
            >
              Anotar en el diario
            </Link>
            <DeleteRun run={run} />
          </div>
        )}
      </div>
    </>
  );
}

function NoResult({ run }: { run: Backtest }) {
  return (
    <Card>
      <h2 className="text-xl">
        {run.status === "failed" ? "No hay ningún resultado" : "Lo cancelaste"}
      </h2>
      <p className="mt-2 mb-5 text-sm">
        {run.failure?.message ?? "Se paró antes de terminar, y no se guardó ninguna cifra."}
      </p>
      {run.change ? (
        <Link
          href={`/strategies/${run.strategy_id}/robustness?version=${run.version}`}
          className={buttonClass()}
        >
          Volver a probar los valores
        </Link>
      ) : (
        <RunAgain run={run} />
      )}
    </Card>
  );
}

async function Report({
  run,
  report,
  page,
}: {
  run: Backtest;
  report: BacktestReport;
  page: number;
}) {
  const api = await serverApi();
  const trades = unwrap(
    await api.GET("/api/v1/backtests/{run_id}/trades", {
      params: { path: { run_id: run.id }, query: { limit: SIZE, offset: (page - 1) * SIZE } },
    }),
  );
  const path = `/strategies/backtests/${run.id}`;
  const { dataset, engine, strategy_sha256, calendar } = report.manifest as Manifest;
  return (
    <>
      <div className="rounded-lg bg-accent-soft p-4 text-sm">
        <p className="font-medium">Antes de mirar las cifras</p>
        <ul className="mt-2 list-disc space-y-1 pl-5">
          {report.warnings.map((warning) => (
            <li key={warning}>{warning}</li>
          ))}
        </ul>
      </div>
      <Card>
        <h2 className="mb-5 text-xl">Resultado</h2>
        <Metrics metrics={pick(report.metrics, MAIN)} large />
        {report.fall && (
          <div className="mt-6">
            <FallDetail fall={report.fall} />
          </div>
        )}
      </Card>
      <EquityChart report={report} />
      <Card>
        <h2 className="mb-5 text-xl">Costes</h2>
        <Metrics metrics={pick(report.metrics, COSTS)} />
      </Card>
      <Card>
        <h2 className="mb-5 text-xl">Otras medidas</h2>
        <Metrics metrics={others(report.metrics)} />
      </Card>
      <Card id="operaciones">
        <h2 className="mb-1 text-xl">Operaciones</h2>
        <p className="mb-4 text-sm text-muted">
          Abre una para ver por qué se compró, a qué precio y cómo sale su resultado.
        </p>
        {trades.total === 0 ? (
          <p className="text-sm">
            No se compró nada. Terminó bien: ninguna empresa cumplió las reglas y pudo comprarse.
          </p>
        ) : (
          <TradeTable run={run.id} trades={trades.items} />
        )}
        <Pages
          path={(n) => `${path}?pagina=${n}#operaciones`}
          page={page}
          size={SIZE}
          total={trades.total}
        />
      </Card>
      <Card>
        <h2 className="mb-1 text-xl">Órdenes</h2>
        <p className="mb-4 text-sm text-muted">
          {formatNumber(report.signals)} decididas, {formatNumber(report.filled)} hechas.
        </p>
        {report.rejections.length > 0 && (
          <dl className="mb-5 divide-y divide-line border-y border-line text-sm">
            {report.rejections.map((one) => (
              <div key={one.reason} className="flex justify-between gap-6 py-2.5">
                <dt>No hechas: {one.text}</dt>
                <dd className="font-mono">{formatNumber(one.orders)}</dd>
              </div>
            ))}
          </dl>
        )}
        <Link href={`${path}/orders`} className={buttonClass("secondary")}>
          Ver todas las órdenes
        </Link>
      </Card>
      <Card>
        <h2 className="mb-1 text-xl">Con qué se hizo</h2>
        <p className="mb-4 text-sm text-muted">
          Con las mismas entradas sale siempre la misma huella de resultado.
        </p>
        <dl className="divide-y divide-line border-y border-line text-sm">
          {[
            ["Datos", `${dataset.source}, versión ${dataset.version}`],
            ["Huella de los datos", dataset.checksum],
            ["Huella de las reglas", strategy_sha256],
            ["Motor", engine],
            ["Calendario", calendar],
            ["Azar", "No interviene"],
            ["Huella del resultado", report.result_sha256],
          ].map(([label, value]) => (
            <div key={label} className="grid gap-x-6 gap-y-1 py-2.5 sm:grid-cols-[14rem_1fr]">
              <dt className="text-muted">{label}</dt>
              <dd className="min-w-0 font-mono break-all">{value}</dd>
            </div>
          ))}
        </dl>
        <a
          href={`/api/v1/backtests/${run.id}/export`}
          download
          className={`${buttonClass("secondary")} mt-5`}
        >
          Descargar todo (JSON)
        </a>
      </Card>
    </>
  );
}

type Manifest = {
  engine: string;
  strategy_sha256: string;
  calendar: string;
  dataset: { source: string; version: string; checksum: string };
};
