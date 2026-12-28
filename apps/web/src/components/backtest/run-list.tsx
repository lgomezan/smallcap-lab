import Link from "next/link";
import { buttonClass, Tag } from "@/components/ui";
import type { BacktestBrief } from "@/lib/api/types";
import { formatRatio, formatUsd, MAX_COMPARED, runName, STATUSES } from "@/lib/backtest";
import { formatDateTime } from "@/lib/labels";

/** A plain form: what is chosen travels in the address, and the page can be shared or kept. */
export function RunList({ runs }: { runs: BacktestBrief[] }) {
  const comparable = runs.filter((run) => run.headline).length > 1;
  return (
    <form action="/strategies/backtests/compare">
      <ul className="divide-y divide-line border-y border-line text-sm">
        {runs.map((run) => (
          <li key={run.id} className="flex items-center gap-3">
            {comparable && (
              <span className="flex size-11 shrink-0 items-center justify-center">
                {run.headline && (
                  <input
                    type="checkbox"
                    name="run"
                    value={run.id}
                    aria-label={`Comparar: ${runName(run)}, ${formatDateTime(run.created_at)}`}
                    className="size-5 accent-(--accent)"
                  />
                )}
              </span>
            )}
            <Link
              href={`/strategies/backtests/${run.id}`}
              className="group flex min-w-0 flex-wrap items-center gap-x-4 gap-y-1 py-3"
            >
              <span className="font-medium underline-offset-4 group-hover:underline">
                {runName(run)}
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
      {comparable && (
        <div className="mt-4 flex flex-wrap items-center gap-3">
          <button className={buttonClass("secondary")}>Comparar los marcados</button>
          <span className="text-sm text-muted">Entre 2 y {MAX_COMPARED}.</span>
        </div>
      )}
    </form>
  );
}
