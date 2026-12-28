"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import { Button, FormError } from "@/components/ui";
import { attempt } from "@/lib/api/errors";
import { leaveTo } from "@/lib/leave";
import { useHydrated } from "@/lib/use-hydrated";

/** Two steps, and the second one says what is lost. */
export function ConfirmDelete({
  label,
  confirm,
  then,
  remove,
}: {
  label: string;
  confirm: string;
  then: string;
  remove: () => Promise<{ error?: unknown; response: Response }>;
}) {
  const router = useRouter();
  const hydrated = useHydrated();
  const [busy, setBusy] = useState(false);
  const [confirming, setConfirming] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function run() {
    setBusy(true);
    setError(null);
    const result = await attempt(remove());
    if (result.ok) {
      router.push(then);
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
            <Button disabled={busy} onClick={run}>
              {confirm}
            </Button>
            <Button variant="secondary" disabled={busy} onClick={() => setConfirming(false)}>
              No borrar
            </Button>
          </>
        ) : (
          <Button variant="secondary" disabled={!hydrated} onClick={() => setConfirming(true)}>
            {label}
          </Button>
        )}
      </div>
      <FormError message={error} />
    </div>
  );
}
