import type { BacktestMetric, BacktestReport } from "@/lib/api/types";
import { formatMetric, formatUsd } from "@/lib/backtest";
import { formatShortDate } from "@/lib/labels";

/** Every figure with its formula, and with the reason when there is none. */
export function Metrics({ metrics, large }: { metrics: BacktestMetric[]; large?: boolean }) {
  return (
    <dl
      className={`grid gap-x-8 gap-y-6 ${large ? "sm:grid-cols-2 lg:grid-cols-3" : "sm:grid-cols-2"}`}
    >
      {metrics.map((metric) => (
        <div key={metric.key}>
          <dt className="text-sm font-medium">{metric.label}</dt>
          <dd>
            <span
              className={`block font-mono ${large ? "text-2xl" : "text-lg"} ${metric.value === null ? "text-muted" : ""}`}
            >
              {formatMetric(metric)}
            </span>
            {metric.reason && <span className="mt-1 block text-sm">{metric.reason}</span>}
            <span className="mt-1 block text-sm text-muted">{metric.formula}</span>
          </dd>
        </div>
      ))}
    </dl>
  );
}

export function FallDetail({ fall }: { fall: NonNullable<BacktestReport["fall"]> }) {
  return (
    <p className="text-sm text-muted">
      La peor caída fue de {formatUsd(fall.amount)}: desde el {formatShortDate(fall.peak_on)} hasta
      el {formatShortDate(fall.lowest_on)}.{" "}
      {fall.recovered_on
        ? `Se recuperó el ${formatShortDate(fall.recovered_on)}, ${fall.sessions} sesiones después del máximo.`
        : `No se había recuperado al terminar, ${fall.sessions} sesiones después del máximo.`}
    </p>
  );
}
