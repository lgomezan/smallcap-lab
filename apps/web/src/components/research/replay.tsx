"use client";

import { useRouter } from "next/navigation";
import { useState, useTransition } from "react";
import { ConfirmDelete } from "@/components/confirm-delete";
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

export const DeleteCase = ({ id }: { id: string }) => (
  <ConfirmDelete
    label="Borrar caso"
    confirm="Borrar el caso y sus notas"
    then="/market/cases"
    remove={() =>
      api.DELETE("/api/v1/research/cases/{case_id}", { params: { path: { case_id: id } } })
    }
  />
);
