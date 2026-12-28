"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { ProgressBar } from "@/components/academy/progress-bar";
import { ConfirmDelete } from "@/components/confirm-delete";
import { Button, Card, FormError } from "@/components/ui";
import { api } from "@/lib/api/client";
import { attempt } from "@/lib/api/errors";
import type { Backtest } from "@/lib/api/types";
import { isActive } from "@/lib/backtest";
import { formatNumber } from "@/lib/labels";
import { leaveTo } from "@/lib/leave";
import { useHydrated } from "@/lib/use-hydrated";

const EVERY = 1000;

/** Asks the server how it goes. What is seen is what the server says, never an estimate. */
export function Progress({ run }: { run: Backtest }) {
  const router = useRouter();
  const hydrated = useHydrated();
  const [now, setNow] = useState(run);
  const [error, setError] = useState<string | null>(null);
  const params = { path: { run_id: run.id } };
  const { id } = run;

  useEffect(() => {
    let timer: ReturnType<typeof setTimeout>;
    let left = false;
    async function look() {
      const path = { run_id: id };
      const result = await attempt(api.GET("/api/v1/backtests/{run_id}", { params: { path } }));
      if (left) return;
      if (!result.ok) {
        if (result.status === 401) return leaveTo("/login?motivo=sesion");
        setError(result.message);
      } else if (result.data) {
        setError(null);
        if (!isActive(result.data.status)) return router.refresh();
        setNow(result.data);
      }
      timer = setTimeout(look, EVERY);
    }
    timer = setTimeout(look, EVERY);
    return () => {
      left = true;
      clearTimeout(timer);
    };
  }, [id, router]);

  async function cancel() {
    const result = await attempt(api.POST("/api/v1/backtests/{run_id}/cancel", { params }));
    if (!result.ok) return setError(result.message);
    if (result.data && isActive(result.data.status)) setNow(result.data);
    else router.refresh();
  }

  const { sessions_done: done, sessions_total: total } = now;
  return (
    <Card>
      <h2 className="text-xl" role="status">
        {now.cancel_requested
          ? "Cancelando…"
          : now.status === "queued"
            ? "En cola"
            : "Haciendo las cuentas"}
      </h2>
      <p className="mt-2 mb-4 text-sm text-muted">
        {now.status === "queued"
          ? "Empezará en cuanto termine lo que haya delante. Puedes salir de esta página."
          : total
            ? `Sesión ${formatNumber(done)} de ${formatNumber(total)}. No hay cifras hasta que termine.`
            : "Leyendo los datos. No hay cifras hasta que termine."}
      </p>
      <ProgressBar done={done} total={total ?? 0} />
      <Button
        variant="secondary"
        className="mt-5"
        disabled={!hydrated || now.cancel_requested}
        onClick={cancel}
      >
        Cancelar
      </Button>
      <div className="mt-4">
        <FormError message={error} />
      </div>
    </Card>
  );
}

export function RunAgain({ run }: { run: Backtest }) {
  const router = useRouter();
  const hydrated = useHydrated();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function again() {
    setBusy(true);
    const { strategy_id, version, scenario, part } = run;
    // Nothing was seen of a final test that did not finish: it had already been confirmed.
    const body = { strategy_id, version, scenario, part, confirmed: true };
    const result = await attempt(api.POST("/api/v1/backtests", { body }));
    if (result.ok && result.data) return router.push(`/strategies/backtests/${result.data.id}`);
    setBusy(false);
    if (!result.ok) setError(result.message);
  }

  return (
    <div className="space-y-3">
      <Button disabled={busy || !hydrated} onClick={again}>
        Intentarlo de nuevo
      </Button>
      <FormError message={error} />
    </div>
  );
}

export const DeleteRun = ({ run }: { run: Backtest }) => (
  <ConfirmDelete
    label="Borrar backtest"
    confirm="Borrarlo para siempre"
    then={`/strategies/${run.strategy_id}?version=${run.version}`}
    remove={() =>
      api.DELETE("/api/v1/backtests/{run_id}", { params: { path: { run_id: run.id } } })
    }
  />
);
