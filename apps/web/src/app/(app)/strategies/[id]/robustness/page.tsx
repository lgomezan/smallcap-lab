import type { Metadata } from "next";
import { Breadcrumbs } from "@/components/academy/breadcrumbs";
import { ResultTable } from "@/components/backtest/compared";
import { KeepUpToDate, OpenFinalTest, TryCosts, TryNearby } from "@/components/backtest/lab";
import { buttonClass, Card, Tag } from "@/components/ui";
import { serverApi, unwrap } from "@/lib/api/server";
import type { ComparedRun, Robustness } from "@/lib/api/types";
import {
  CHECK_STATES,
  DEMO,
  formatRatio,
  isActive,
  plainNumber,
  readPage,
  SCENARIOS,
} from "@/lib/backtest";
import { formatShortDate } from "@/lib/labels";
import { textParam } from "@/lib/market";

export const metadata: Metadata = { title: "Poner a prueba" };

const SHOWN = ["net", "return", "drawdown", "closed", "win_rate", "profit_factor"];

export default async function RobustnessPage({
  params,
  searchParams,
}: PageProps<"/strategies/[id]/robustness">) {
  const [{ id }, search] = await Promise.all([params, searchParams]);
  const version = readPage(textParam(search, "version"));
  const api = await serverApi();
  const lab = unwrap(
    await api.GET("/api/v1/backtests/robustness", {
      params: { query: { strategy_id: id, version } },
    }),
  );
  const all: (ComparedRun | null)[] = [
    ...lab.costs.map((row) => row.done),
    ...lab.final_test.done,
    ...lab.sensitivity.flatMap((one) => one.points.map((point) => point.done)),
  ];
  const working = all.some((done) => done && isActive(done.run.status));
  const usable = lab.blockers.length === 0;
  const place = { strategy: id, version };
  const base = lab.costs.find((row) => row.scenario === "base")?.done ?? null;
  const missing = lab.costs
    .filter((row) => !row.done || (!row.done.metrics && !isActive(row.done.run.status)))
    .map((row) => row.scenario);
  const query = `strategy_id=${id}&version=${version}`;

  return (
    <>
      <Breadcrumbs
        items={[
          { href: "/strategies", label: "Estrategias" },
          { href: `/strategies/${id}?version=${version}`, label: lab.title },
        ]}
      />
      <header className="mb-6">
        <h1 className="text-3xl break-words sm:text-4xl">Poner a prueba «{lab.title}»</h1>
        <p className="mt-3 flex flex-wrap gap-2">
          {lab.label && <Tag>{DEMO}</Tag>}
          <Tag>Versión {version}</Tag>
        </p>
        <p className="mt-3 max-w-prose text-muted">
          Un buen resultado suelto puede ser suerte. Aquí buscas motivos para no fiarte de él.
        </p>
      </header>
      <div className="space-y-5">
        {working && <KeepUpToDate />}
        <VerdictCard lab={lab} />
        <Card>
          <h2 className="mb-1 text-xl">1. Costes</h2>
          <p className="mb-4 max-w-prose text-sm text-muted">
            Las mismas reglas en la parte de ajuste, con costes bajos, medios y altos.
          </p>
          <ResultTable
            label="Costes"
            first="Costes"
            metrics={[...SHOWN, "slippage"]}
            rows={lab.costs.map((row) => ({
              key: row.scenario,
              name: `${SCENARIOS[row.scenario].label} (${formatRatio(row.slippage)})`,
              done: row.done,
            }))}
          />
          {usable && missing.length > 0 && <TryCosts {...place} missing={missing} />}
        </Card>
        <Card>
          <h2 className="mb-1 text-xl">2. Números parecidos</h2>
          <p className="mb-4 max-w-prose text-sm text-muted">
            Si al cambiar un poco un número el resultado se hunde, seguramente describía el pasado.
            Siempre en la parte de ajuste y con costes base. No es para elegir el que más gana.
          </p>
          <div className="divide-y divide-line border-y border-line">
            {lab.sensitivity.map(({ parameter, points }) => {
              const pending = points.some(
                (point) =>
                  !point.original &&
                  (!point.done || (!point.done.metrics && !isActive(point.done.run.status))),
              );
              const tried = points.some((point) => !point.original && point.done);
              return (
                <section key={parameter.path} className="py-4">
                  <h3 className="text-sm font-medium">
                    {parameter.label}: {plainNumber(parameter.value)}
                  </h3>
                  {tried && (
                    <div className="mt-3">
                      <ResultTable
                        label={parameter.label}
                        first="Valor"
                        metrics={SHOWN}
                        rows={points.map((point) => ({
                          key: point.value,
                          name: (
                            <span className="flex items-center gap-2 font-mono">
                              {plainNumber(point.value)}
                              {point.original && <Tag>El tuyo</Tag>}
                            </span>
                          ),
                          done: point.done,
                        }))}
                      />
                    </div>
                  )}
                  {usable && pending && (
                    <TryNearby {...place} parameter={parameter.path} label={parameter.label} />
                  )}
                </section>
              );
            })}
          </div>
        </Card>
        <Card>
          <h2 className="mb-1 text-xl">3. Prueba final</h2>
          <p className="mb-4 max-w-prose text-sm text-muted">
            Del {formatShortDate(lab.final_test.start)} al {formatShortDate(lab.final_test.end)}:
            fechas que las reglas no han visto. Solo sirve la primera vez, así que déjala para el
            final.
          </p>
          <p className="mb-4 text-sm break-words">
            <span className="font-medium">Escribiste que la idea se descarta si:</span>{" "}
            {lab.refuted_if}
          </p>
          {lab.final_test.notices.length > 0 && (
            <ul className="mb-4 space-y-2 rounded-lg bg-accent-soft p-4 text-sm">
              {lab.final_test.notices.map((notice) => (
                <li key={notice}>{notice}</li>
              ))}
            </ul>
          )}
          <FinalTest lab={lab} base={base} usable={usable} place={place} />
        </Card>
        <Card>
          <h2 className="mb-1 text-xl">Informe completo</h2>
          <p className="mb-4 max-w-prose text-sm text-muted">
            Reglas, datos, motor, costes, supuestos, límites, todos los intentos y tu diario. Con
            él, otra persona puede comprobarlo.
          </p>
          {usable ? (
            <div className="flex flex-wrap gap-3">
              <a
                href={`/api/v1/backtests/audit/report.md?${query}`}
                download
                className={buttonClass("secondary")}
              >
                Descargar para leer
              </a>
              <a
                href={`/api/v1/backtests/audit?${query}`}
                download
                className={buttonClass("secondary")}
              >
                Descargar los datos (JSON)
              </a>
            </div>
          ) : (
            <p className="text-sm">No está disponible con estos datos.</p>
          )}
        </Card>
      </div>
    </>
  );
}

function VerdictCard({ lab }: { lab: Robustness }) {
  return (
    <Card>
      <h2 className="text-xl">{lab.verdict.title}</h2>
      <p className="mt-2 mb-4 max-w-prose text-sm">{lab.verdict.text}</p>
      {lab.blockers.map((blocker) => (
        <p key={blocker} className="mb-4 text-sm">
          {blocker}
        </p>
      ))}
      <ul className="divide-y divide-line border-y border-line text-sm">
        {lab.verdict.checks.map((check) => (
          <li key={check.key} className="grid gap-x-6 gap-y-1 py-2.5 sm:grid-cols-[6rem_1fr]">
            <span>
              <Tag>{CHECK_STATES[check.state]}</Tag>
            </span>
            <span className="min-w-0">
              <span className="font-medium">{check.label}.</span> {check.text}
            </span>
          </li>
        ))}
      </ul>
    </Card>
  );
}

function FinalTest({
  lab,
  base,
  usable,
  place,
}: {
  lab: Robustness;
  base: ComparedRun | null;
  usable: boolean;
  place: { strategy: string; version: number };
}) {
  const done = lab.final_test.done.find((one) => one.run.scenario === "base") ?? null;
  if (done && (done.run.status === "succeeded" || isActive(done.run.status)))
    return (
      <>
        <ResultTable
          label="Ajuste y prueba final"
          first="Parte, con costes base"
          metrics={SHOWN}
          rows={[
            { key: "ajuste", name: "Ajuste", done: base },
            { key: "prueba final", name: "Prueba final", done },
          ]}
        />
        <p className="mt-4 text-sm text-muted">
          Cada parte empieza con el capital inicial y dura distinto: compara porcentajes, no
          dólares.
        </p>
      </>
    );
  if (!usable) return <p className="text-sm">No se puede con estos datos.</p>;
  if (!lab.final_test.ready) return <p className="text-sm">{lab.final_test.reason}</p>;
  return (
    <>
      {done && (
        <p className="mb-4 text-sm">El último intento no terminó, y no enseñó ninguna cifra.</p>
      )}
      <OpenFinalTest {...place} first={lab.final_test.notices.length === 0} />
    </>
  );
}
