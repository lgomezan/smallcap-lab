import Link from "next/link";
import type { ReactNode } from "react";
import { Tag } from "@/components/ui";
import type { ComparedRun } from "@/lib/api/types";
import { formatMetric, STATUSES } from "@/lib/backtest";

const cell = "px-3 py-3 first:pl-0 last:pr-0";

/** Results as rows, always in the order given: never sorted by what they made. */
export function ResultTable({
  label,
  first,
  rows,
  metrics,
}: {
  label: string;
  first: string;
  rows: { key: string; name: ReactNode; done: ComparedRun | null }[];
  metrics: string[];
}) {
  const names = rows.flatMap((row) => row.done?.metrics ?? []);
  const shown = metrics.flatMap((key) => names.find((metric) => metric.key === key) ?? []);
  return (
    <div tabIndex={0} role="region" aria-label={label} className="overflow-x-auto">
      <table className="w-full text-sm">
        <thead>
          <tr className="border-b border-line-strong text-left">
            <th scope="col" className={`${cell} font-medium`}>
              {first}
            </th>
            {shown.map((metric) => (
              <th key={metric.key} scope="col" className={`${cell} text-right font-medium`}>
                {metric.label}
              </th>
            ))}
            <th scope="col" className={`${cell} text-right font-medium`}>
              Detalle
            </th>
          </tr>
        </thead>
        <tbody className="divide-y divide-line">
          {rows.map(({ key, name, done }) => (
            <tr key={key}>
              <th scope="row" className={`${cell} text-left font-normal`}>
                {name}
              </th>
              {shown.map(({ key: wanted }) => {
                const metric = done?.metrics?.find((one) => one.key === wanted);
                return (
                  <td key={wanted} className={`${cell} text-right font-mono whitespace-nowrap`}>
                    {metric ? formatMetric(metric) : "Sin cifras"}
                  </td>
                );
              })}
              <td className={`${cell} text-right whitespace-nowrap`}>
                {done ? (
                  <Link
                    href={`/strategies/backtests/${done.run.id}`}
                    className="underline underline-offset-4"
                    aria-label={`${done.metrics ? "Ver" : STATUSES[done.run.status]}: ${label}, ${key}`}
                  >
                    {done.metrics ? "Ver" : STATUSES[done.run.status]}
                  </Link>
                ) : (
                  <Tag>Sin probar</Tag>
                )}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
