"use client";

import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";
import { Button, FormError, TextField } from "@/components/ui";
import { api } from "@/lib/api/client";
import { attempt } from "@/lib/api/errors";
import { leaveTo } from "@/lib/leave";
import { useHydrated } from "@/lib/use-hydrated";

export function OpenCase({
  request,
}: {
  request: { snapshot_id: string; as_of: string; instrument_id: string; run_id: string | null };
}) {
  const router = useRouter();
  const hydrated = useHydrated();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function open(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const title = String(new FormData(event.currentTarget).get("title")).trim();
    if (!title) return setError("Ponle un título para reconocerlo después.");
    setBusy(true);
    setError(null);
    const result = await attempt(
      api.POST("/api/v1/research/cases", { body: { ...request, title } }),
    );
    if (result.ok && result.data) return router.push(`/market/cases/${result.data.id}`);
    setBusy(false);
    if (result.ok) return;
    if (result.status === 401) leaveTo("/login?motivo=sesion");
    else setError(result.message);
  }

  return (
    <form method="post" onSubmit={open} className="max-w-xl space-y-4">
      <div className="flex flex-wrap items-end gap-3">
        <div className="min-w-0 flex-1 basis-56">
          <TextField id="titulo" name="title" label="Título del caso" required maxLength={120} />
        </div>
        <Button type="submit" variant="secondary" disabled={busy || !hydrated}>
          Abrir caso
        </Button>
      </div>
      <FormError message={error} />
    </form>
  );
}
