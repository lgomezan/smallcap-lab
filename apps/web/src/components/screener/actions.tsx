"use client";

import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";
import { Button, buttonClass, FormError, TextField } from "@/components/ui";
import { api } from "@/lib/api/client";
import { attempt } from "@/lib/api/errors";
import type { ScreenerDefinition } from "@/lib/api/types";
import { leaveTo } from "@/lib/leave";
import { useHydrated } from "@/lib/use-hydrated";

export function SaveSearch({
  request,
}: {
  request: { snapshot_id: string; as_of: string; definition: ScreenerDefinition };
}) {
  const router = useRouter();
  const hydrated = useHydrated();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const name = String(new FormData(event.currentTarget).get("name")).trim();
    if (!name) return setError("Ponle un nombre para reconocerla después.");
    setBusy(true);
    setError(null);
    const result = await attempt(
      api.POST("/api/v1/screeners/runs", { body: { ...request, name } }),
    );
    if (result.ok && result.data) return router.push(`/market/screener/runs/${result.data.id}`);
    setBusy(false);
    if (result.ok) return;
    if (result.status === 401) leaveTo("/login?motivo=sesion");
    else setError(result.message);
  }

  return (
    <form method="post" onSubmit={save} className="max-w-xl space-y-4">
      <div className="flex flex-wrap items-end gap-3">
        <div className="min-w-0 flex-1 basis-56">
          <TextField
            id="nombre"
            name="name"
            label="Nombre de la búsqueda"
            required
            maxLength={80}
          />
        </div>
        <Button type="submit" variant="secondary" disabled={busy || !hydrated}>
          Guardar búsqueda
        </Button>
      </div>
      <FormError message={error} />
    </form>
  );
}

export function RunActions({ id, exportAllowed }: { id: string; exportAllowed: boolean }) {
  const router = useRouter();
  const hydrated = useHydrated();
  const [busy, setBusy] = useState(false);
  const [confirming, setConfirming] = useState(false);
  const [verified, setVerified] = useState<boolean | null>(null);
  const [error, setError] = useState<string | null>(null);
  const params = { path: { run_id: id } };

  function failed(result: { status: number; message: string }) {
    setBusy(false);
    if (result.status === 401) leaveTo("/login?motivo=sesion");
    else setError(result.message);
  }

  async function verify() {
    setBusy(true);
    setError(null);
    setVerified(null);
    const result = await attempt(
      api.POST("/api/v1/screeners/runs/{run_id}/verification", { params }),
    );
    if (!result.ok) return failed(result);
    setBusy(false);
    setVerified(result.data?.identical ?? null);
  }

  async function remove() {
    setBusy(true);
    setError(null);
    const result = await attempt(api.DELETE("/api/v1/screeners/runs/{run_id}", { params }));
    if (!result.ok) return failed(result);
    router.push("/market/screener");
    router.refresh();
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap gap-3">
        <Button variant="secondary" disabled={busy || !hydrated} onClick={verify}>
          Repetir y comparar
        </Button>
        {exportAllowed && (
          <a
            href={`/api/v1/screeners/runs/${id}/export.csv`}
            download
            className={buttonClass("secondary")}
          >
            Descargar CSV
          </a>
        )}
        {confirming ? (
          <>
            <Button disabled={busy} onClick={remove}>
              Borrar para siempre
            </Button>
            <Button variant="secondary" disabled={busy} onClick={() => setConfirming(false)}>
              No borrar
            </Button>
          </>
        ) : (
          <Button
            variant="secondary"
            disabled={busy || !hydrated}
            onClick={() => setConfirming(true)}
          >
            Borrar
          </Button>
        )}
      </div>
      <p className="text-sm text-muted">
        {exportAllowed
          ? "El CSV incluye también las que se quedan fuera y su motivo. Separa con comas y usa punto decimal: en Excel en español, ábrelo desde Datos → Desde texto o CSV."
          : "Los derechos de estos datos no permiten descargarlos."}
      </p>
      <p role="status" className="text-sm">
        {verified === true &&
          "Resultado idéntico: la búsqueda, hecha otra vez desde cero, da exactamente lo mismo."}
        {verified === false &&
          "El resultado ya no es idéntico: el cálculo ha cambiado desde que la guardaste. Aquí sigue el original."}
      </p>
      <FormError message={error} />
    </div>
  );
}
