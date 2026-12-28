"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { Button, FormError } from "@/components/ui";
import { api } from "@/lib/api/client";
import { attempt } from "@/lib/api/errors";
import type { Scenario } from "@/lib/backtest";
import { leaveTo } from "@/lib/leave";
import { useHydrated } from "@/lib/use-hydrated";

const EVERY = 1500;

/** While something is being worked out, the page asks the server for its figures again. */
export function KeepUpToDate() {
  const router = useRouter();
  useEffect(() => {
    const timer = setInterval(() => router.refresh(), EVERY);
    return () => clearInterval(timer);
  }, [router]);
  return (
    <p role="status" className="rounded-lg bg-accent-soft p-4 text-sm">
      Hay backtests en marcha. La página se actualiza sola.
    </p>
  );
}

type Asked = Promise<{ error?: unknown; response: Response }>;

function useAsk() {
  const router = useRouter();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function ask(what: () => Asked) {
    setBusy(true);
    setError(null);
    const result = await attempt(what());
    setBusy(false);
    if (result.ok) router.refresh();
    else if (result.status === 401) leaveTo("/login?motivo=sesion");
    else setError(result.message);
    return result.ok;
  }
  return { ask, busy, error };
}

type Version = { strategy: string; version: number };

/** Only the ones that are missing, one after another: they all go to the same queue. */
export function TryCosts({ strategy, version, missing }: Version & { missing: Scenario[] }) {
  const hydrated = useHydrated();
  const { ask, busy, error } = useAsk();

  async function start() {
    for (const scenario of missing) {
      const body = {
        strategy_id: strategy,
        version,
        scenario,
        part: "in_sample",
        confirmed: false,
      } as const;
      if (!(await ask(() => api.POST("/api/v1/backtests", { body })))) return;
    }
  }

  return (
    <div className="mt-5 space-y-3">
      <Button disabled={busy || !hydrated} onClick={start}>
        Probar los costes que faltan
      </Button>
      <FormError message={error} />
    </div>
  );
}

export function TryNearby({
  strategy,
  version,
  parameter,
  label,
}: Version & { parameter: string; label: string }) {
  const hydrated = useHydrated();
  const { ask, busy, error } = useAsk();
  const body = { strategy_id: strategy, version, parameter };
  return (
    <div className="mt-3 space-y-3">
      <Button
        variant="secondary"
        disabled={busy || !hydrated}
        aria-label={`Probar valores cercanos. ${label}`}
        onClick={() => ask(() => api.POST("/api/v1/backtests/sensitivity", { body }))}
      >
        Probar valores cercanos
      </Button>
      <FormError message={error} />
    </div>
  );
}

/** Two steps: once seen, these dates are never new again. */
export function OpenFinalTest({ strategy, version, first }: Version & { first: boolean }) {
  const hydrated = useHydrated();
  const { ask, busy, error } = useAsk();
  const [decided, setDecided] = useState(false);

  const body = {
    strategy_id: strategy,
    version,
    scenario: "base",
    part: "out_of_sample",
    confirmed: decided,
  } as const;

  return (
    <div className="space-y-4">
      <label className="flex min-h-11 cursor-pointer items-start gap-3 text-sm">
        <input
          type="checkbox"
          checked={decided}
          disabled={!hydrated}
          onChange={(event) => setDecided(event.target.checked)}
          className="mt-0.5 size-5 shrink-0 accent-(--accent)"
        />
        <span>
          Las reglas están decididas.{" "}
          {first
            ? "Sé que, después de verla, estas fechas dejan de ser nuevas para siempre."
            : "Sé que esta prueba ya no es limpia."}
        </span>
      </label>
      <Button
        disabled={busy || !hydrated || !decided}
        onClick={() => ask(() => api.POST("/api/v1/backtests", { body }))}
      >
        Abrir la prueba final
      </Button>
      <FormError message={error} />
    </div>
  );
}
