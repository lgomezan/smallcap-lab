"use client";

import { useRouter } from "next/navigation";
import { useState, useTransition } from "react";
import { Button, FormError } from "@/components/ui";
import { api } from "@/lib/api/client";
import { attempt } from "@/lib/api/errors";
import { leaveTo } from "@/lib/leave";
import { useHydrated } from "@/lib/use-hydrated";

/** The next session is asked for only when a button is pressed: until then it is not here. */
export function Advance({
  id,
  asOf,
  canAdvance,
}: {
  id: string;
  asOf: string;
  canAdvance: boolean;
}) {
  const router = useRouter();
  const hydrated = useHydrated();
  const [busy, setBusy] = useState(false);
  const [refreshing, refresh] = useTransition();
  const [error, setError] = useState<string | null>(null);

  async function advance(sessions: number) {
    setBusy(true);
    setError(null);
    const result = await attempt(
      api.POST("/api/v1/research/cases/{case_id}/advance", {
        params: { path: { case_id: id } },
        body: { after: asOf, sessions },
      }),
    );
    setBusy(false);
    if (!result.ok) {
      if (result.status === 401) return leaveTo("/login?motivo=sesion");
      setError(result.message);
      if (result.status !== 409) return;
    }
    refresh(() => router.refresh());
  }

  if (!canAdvance)
    return (
      <p className="mt-4 text-sm">Los datos terminan aquí: no hay más sesiones que revelar.</p>
    );
  const disabled = busy || refreshing || !hydrated;
  return (
    <div className="mt-4 space-y-3">
      <div className="flex flex-wrap gap-3">
        <Button disabled={disabled} onClick={() => advance(1)}>
          Revelar la sesión siguiente
        </Button>
        <Button variant="secondary" disabled={disabled} onClick={() => advance(5)}>
          Revelar 5
        </Button>
      </div>
      <FormError message={error} />
    </div>
  );
}

export function DeleteCase({ id }: { id: string }) {
  const router = useRouter();
  const hydrated = useHydrated();
  const [busy, setBusy] = useState(false);
  const [confirming, setConfirming] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function remove() {
    setBusy(true);
    setError(null);
    const result = await attempt(
      api.DELETE("/api/v1/research/cases/{case_id}", { params: { path: { case_id: id } } }),
    );
    if (result.ok) {
      router.push("/market/cases");
      return router.refresh();
    }
    setBusy(false);
    if (result.status === 401) leaveTo("/login?motivo=sesion");
    else setError(result.message);
  }

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap gap-3">
        {confirming ? (
          <>
            <Button disabled={busy} onClick={remove}>
              Borrar el caso y sus notas
            </Button>
            <Button variant="secondary" disabled={busy} onClick={() => setConfirming(false)}>
              No borrar
            </Button>
          </>
        ) : (
          <Button variant="secondary" disabled={!hydrated} onClick={() => setConfirming(true)}>
            Borrar caso
          </Button>
        )}
      </div>
      <FormError message={error} />
    </div>
  );
}
