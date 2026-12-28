import Link from "next/link";
import { Tag } from "@/components/ui";
import type { BacktestBrief } from "@/lib/api/types";
import { formatRatio, formatUsd, SCENARIOS, STATUSES } from "@/lib/backtest";
import { formatDateTime } from "@/lib/labels";

export function RunList({ runs }: { runs: BacktestBrief[] }) {
  return (
    <ul className="divide-y divide-line border-y border-line text-sm">
      {runs.map((run) => (
        <li key={run.id}>
          <Link
            href={`/strategies/backtests/${run.id}`}
            className="group flex flex-wrap items-center gap-x-4 gap-y-1 py-3"
          >
            <span className="font-medium underline-offset-4 group-hover:underline">
              Versión {run.version} · Costes: {SCENARIOS[run.scenario].label.toLowerCase()}
            </span>
            {run.headline ? (
              <span className="font-mono">
                {formatUsd(run.headline.net, true)} ({formatRatio(run.headline.ratio, true)})
              </span>
            ) : (
              <Tag>{run.status === "succeeded" ? "Datos bloqueados" : STATUSES[run.status]}</Tag>
            )}
            <span className="text-muted">{formatDateTime(run.created_at)}</span>
          </Link>
        </li>
      ))}
    </ul>
  );
}
