"use client";

import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";
import { Button, FormError, TextField } from "@/components/ui";
import { api } from "@/lib/api/client";
import { attempt } from "@/lib/api/errors";
import { leaveTo } from "@/lib/leave";
import { useHydrated } from "@/lib/use-hydrated";

/** Administration only. What the rules blocked cannot be opened from here. */
export function BlockDataset({ id, blocked }: { id: string; blocked: boolean }) {
  const router = useRouter();
  const hydrated = useHydrated();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const params = { path: { snapshot_id: id } };

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const reason = String(new FormData(event.currentTarget).get("reason") ?? "").trim();
    setBusy(true);
    setError(null);
    const url = "/api/v1/admin/datasets/{snapshot_id}/block";
    const result = blocked
      ? await attempt(api.DELETE(url, { params }))
      : await attempt(api.PUT(url, { params, body: { reason } }));
    setBusy(false);
    if (result.ok) router.refresh();
    else if (result.status === 401) leaveTo("/login?motivo=sesion");
    else setError(result.message);
  }

  return (
    <form method="post" onSubmit={submit} className="max-w-xl space-y-4">
      {!blocked && (
        <TextField
          id="motivo"
          name="reason"
          label="Motivo"
          hint="Lo verá todo el mundo."
          required
          minLength={5}
          maxLength={300}
        />
      )}
      <Button type="submit" variant="secondary" disabled={busy || !hydrated}>
        {blocked ? "Quitar el bloqueo" : "Bloquear estos datos"}
      </Button>
      <FormError message={error} />
    </form>
  );
}
