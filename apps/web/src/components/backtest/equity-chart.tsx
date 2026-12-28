"use client";

import { useMemo, useState } from "react";
import { DataTable, HorizontalGrid, RangeField, Results, scale } from "@/components/figures/parts";
import { Tag } from "@/components/ui";
import type { BacktestReport } from "@/lib/api/types";
import { DEMO, falls, formatRatio, formatUsd } from "@/lib/backtest";
import { formatNumber, formatShortDate } from "@/lib/labels";
import { ticks } from "@/lib/market";
import { useWidth } from "@/lib/use-width";

const EQUITY = { top: 28, bottom: 240 };
const FALL = { top: 286, bottom: 356 };
const HEIGHT = 384;
const CHARACTER = 7.3;

const whole = (value: number) => formatNumber(value);
const percent = (value: number) =>
  `${formatNumber(value * 100, value * 100 === Math.round(value * 100) ? 0 : 1)} %`;

/** Two scales, two charts: money above, and below how far it is from its best moment. */
export function EquityChart({ report }: { report: BacktestReport }) {
  const { series } = report;
  const initial = Number(report.initial_cash);
  const values = useMemo(() => series.map((point) => Number(point.equity)), [series]);
  const down = useMemo(() => falls(values), [values]);
  const [selected, setSelected] = useState(series.length - 1);
  const [ref, width] = useWidth<HTMLDivElement>();
  const point = series[selected]!;

  const low = Math.min(initial, ...values);
  const high = Math.max(initial, ...values);
  const margin = (high - low || high) * 0.05;
  const moneyTicks = ticks(low - margin, high + margin);
  const worst = Math.min(...down, -0.001);
  const fallTicks = ticks(worst, 0, 2).map((t) => (t === 0 ? 0 : t));
  const left =
    12 +
    CHARACTER *
      Math.max(...[...moneyTicks.map(whole), ...fallTicks.map(percent)].map((t) => t.length));
  const x = scale(0, Math.max(1, series.length - 1), left + 2, width - 6);
  const y = scale(low - margin, high + margin, EQUITY.bottom, EQUITY.top);
  const f = scale(worst, 0, FALL.bottom, FALL.top);
  const line = (points: number[], to: (value: number) => number) =>
    points.map((value, i) => `${i ? "L" : "M"}${x(i)} ${to(value)}`).join("");

  function choose(clientX: number, element: SVGSVGElement) {
    const at = (clientX - element.getBoundingClientRect().left - left) / (width - 6 - left);
    setSelected(Math.min(series.length - 1, Math.max(0, Math.round(at * (series.length - 1)))));
  }

  return (
    <figure className="rounded-xl border border-line bg-surface p-4 sm:p-6">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 className="text-xl">Patrimonio en cada cierre</h2>
        {report.label && <Tag>{DEMO}</Tag>}
      </div>
      <div ref={ref} className="mt-4 overflow-hidden contain-inline-size">
        <svg
          role="img"
          aria-label={`Patrimonio en ${series.length} sesiones, de ${formatUsd(initial)} a ${formatUsd(report.final_equity)}. Los valores están en la tabla de datos.`}
          width={width}
          height={HEIGHT}
          className="touch-pan-y"
          onPointerMove={(event) => choose(event.clientX, event.currentTarget)}
          onPointerDown={(event) => choose(event.clientX, event.currentTarget)}
        >
          <text x={left} y={EQUITY.top - 14} className="fill-muted text-xs">
            Patrimonio (USD)
          </text>
          <HorizontalGrid ticks={moneyTicks} y={y} width={width} left={left} format={whole} />
          <line
            x1={left}
            x2={width}
            y1={y(initial)}
            y2={y(initial)}
            strokeDasharray="4 4"
            className="stroke-line-strong"
          />
          <text x={left} y={FALL.top - 14} className="fill-muted text-xs">
            Caída desde el máximo anterior
          </text>
          <HorizontalGrid ticks={fallTicks} y={f} width={width} left={left} format={percent} />
          <path
            d={`${line(down, f)}L${x(series.length - 1)} ${f(0)}L${x(0)} ${f(0)}Z`}
            className="fill-down opacity-25"
          />
          <path d={line(down, f)} strokeWidth={1.5} className="fill-none stroke-down" />
          <line
            x1={x(selected)}
            x2={x(selected)}
            y1={EQUITY.top}
            y2={FALL.bottom}
            className="stroke-line-strong"
          />
          <path d={line(values, y)} strokeWidth={2} className="fill-none stroke-ink" />
          <circle
            cx={x(selected)}
            cy={y(values[selected]!)}
            r={5}
            strokeWidth={2}
            className="fill-accent stroke-surface"
          />
          <text x={left} y={HEIGHT - 6} className="fill-muted text-xs">
            {formatShortDate(series[0]!.on)}
          </text>
          <text x={width - 6} y={HEIGHT - 6} textAnchor="end" className="fill-muted text-xs">
            {formatShortDate(series.at(-1)!.on)}
          </text>
        </svg>
      </div>
      <div className="mt-4 space-y-5">
        <RangeField
          id="session"
          label="Sesión"
          min={1}
          max={series.length}
          value={selected + 1}
          display={formatShortDate(point.on)}
          onChange={(value) => setSelected(value - 1)}
        />
        <Results
          items={[
            ["Patrimonio", formatUsd(point.equity)],
            ["Sin invertir", formatUsd(point.cash)],
            ["Empresas en cartera", formatNumber(point.positions)],
            ["Caída desde el máximo", formatRatio(down[selected]!)],
          ]}
        />
        <DataTable
          summary="Ver los datos en una tabla"
          head={["Sesión", "Patrimonio", "Sin invertir", "Empresas", "Caída"]}
          rows={series
            .map((one, i) => [
              formatShortDate(one.on),
              formatUsd(one.equity),
              formatUsd(one.cash),
              formatNumber(one.positions),
              formatRatio(down[i]!),
            ])
            .toReversed()}
        />
      </div>
      <figcaption className="mt-5 border-t border-line pt-4 text-sm text-muted">
        La línea discontinua es el capital inicial. Los costes ya están descontados.
      </figcaption>
    </figure>
  );
}
