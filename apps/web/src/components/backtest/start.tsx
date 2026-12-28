"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import { Button, FormError } from "@/components/ui";
import { api } from "@/lib/api/client";
import { attempt } from "@/lib/api/errors";
import type { StrategyDefinition } from "@/lib/api/types";
import { formatRatio, SCENARIOS, type Scenario } from "@/lib/backtest";
import { leaveTo } from "@/lib/leave";
import { useHydrated } from "@/lib/use-hydrated";

/** Only the costs are chosen here: everything else is part of the version, and does not change. */
export function StartBacktest({
  strategy,
  version,
  costs,
  blocked,
}: {
  strategy: string;
  version: number;
  costs: StrategyDefinition["costs"];
  blocked: boolean;
}) {
  const router = useRouter();
  const hydrated = useHydrated();
  const [scenario, setScenario] = useState<Scenario>("base");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function start() {
    setBusy(true);
    setError(null);
    const body = {
      strategy_id: strategy,
      version,
      scenario,
      part: "in_sample",
      confirmed: false,
    } as const;
    const result = await attempt(api.POST("/api/v1/backtests", { body }));
    if (result.ok && result.data) return router.push(`/strategies/backtests/${result.data.id}`);
    setBusy(false);
    if (result.ok) return;
    if (result.status === 401) leaveTo("/login?motivo=sesion");
    else setError(result.message);
  }

  return (
    <div className="space-y-5">
      <fieldset>
        <legend className="mb-2 text-sm font-medium">Costes de cada orden</legend>
        <div className="grid gap-3 sm:grid-cols-3">
          {(Object.keys(SCENARIOS) as Scenario[]).map((key) => (
            <label
              key={key}
              className="flex cursor-pointer gap-3 rounded-lg border border-line p-4 text-sm has-checked:border-accent has-checked:bg-accent-soft"
            >
              <input
                type="radio"
                name="scenario"
                value={key}
                checked={scenario === key}
                disabled={!hydrated}
                onChange={() => setScenario(key)}
                className="mt-0.5 size-4 shrink-0 accent-(--accent)"
              />
              <span>
                <span className="block font-medium">
                  {SCENARIOS[key].label}: slippage del{" "}
                  {formatRatio(Number(costs[`slippage_bps_${key}`]) / 10_000)}
                </span>
                <span className="mt-1 block text-muted">{SCENARIOS[key].text}</span>
              </span>
            </label>
          ))}
        </div>
      </fieldset>
      <Button disabled={busy || !hydrated || blocked} onClick={start}>
        Hacer backtest
      </Button>
      {blocked && (
        <p className="text-sm text-muted">
          No se puede con estos datos. El motivo está al principio de la página.
        </p>
      )}
      <FormError message={error} />
    </div>
  );
}
