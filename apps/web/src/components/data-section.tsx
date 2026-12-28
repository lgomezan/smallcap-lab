"use client";

import { useState, type FormEvent } from "react";
import { api } from "@/lib/api/client";
import { attempt } from "@/lib/api/errors";
import { leaveTo } from "@/lib/leave";
import { useHydrated } from "@/lib/use-hydrated";
import { Button, FormError, TextField } from "./ui";

function download(data: unknown, name: string) {
  const url = URL.createObjectURL(
    new Blob([JSON.stringify(data, null, 2)], { type: "application/json" }),
  );
  const link = document.createElement("a");
  link.href = url;
  link.download = name;
  link.click();
  URL.revokeObjectURL(url);
}

export function DataSection() {
  const hydrated = useHydrated();
  const [busy, setBusy] = useState(false);
  const [exportError, setExportError] = useState<string | null>(null);
  const [deletionError, setDeletionError] = useState<string | null>(null);

  async function exportData() {
    setBusy(true);
    setExportError(null);
    const result = await attempt(api.GET("/api/v1/me/export"));
    setBusy(false);
    if (result.ok) download(result.data, "smallcap-lab-mis-datos.json");
    else if (result.status === 401) leaveTo("/login?motivo=sesion");
    else setExportError(result.message);
  }

  async function deleteAccount(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const password = String(new FormData(event.currentTarget).get("password"));
    setBusy(true);
    setDeletionError(null);
    const result = await attempt(api.POST("/api/v1/me/deletion", { body: { password } }));
    if (result.ok) {
      leaveTo("/login?motivo=borrada");
      return;
    }
    setBusy(false);
    if (result.status === 401) leaveTo("/login?motivo=sesion");
    else setDeletionError(result.message);
  }

  return (
    <>
      <p className="mt-2 mb-5 text-sm text-muted">
        Descarga lo que guardamos sobre ti: tus respuestas iniciales, tu progreso, tus tests, tus
        preguntas al mentor, tus búsquedas guardadas, tus casos con todas sus notas, tus estrategias
        con todas sus versiones, qué backtests pediste, tu diario de experimentos y tus sesiones
        abiertas. Es un archivo de texto en formato JSON.
      </p>
      <Button variant="secondary" disabled={busy || !hydrated} onClick={exportData}>
        Descargar mis datos
      </Button>
      <div className="mt-4">
        <FormError message={exportError} />
      </div>

      <details className="mt-6">
        <summary className="cursor-pointer py-3 font-medium">Borrar mi cuenta</summary>
        <form method="post" onSubmit={deleteAccount} className="mt-2 max-w-md space-y-5">
          <p className="text-sm text-muted">
            Se borran para siempre tu cuenta, tu progreso, tus tests, tus preguntas, tus búsquedas,
            tus casos, tus estrategias, tus backtests y tu diario. No se puede deshacer. Si quieres
            conservar algo, descarga antes tus datos.
          </p>
          <TextField
            id="deletion-password"
            name="password"
            type="password"
            label="Escribe tu contraseña para confirmarlo"
            autoComplete="current-password"
            required
            maxLength={128}
          />
          <FormError message={deletionError} />
          <Button type="submit" variant="secondary" disabled={busy || !hydrated}>
            Borrar mi cuenta para siempre
          </Button>
        </form>
      </details>
    </>
  );
}
