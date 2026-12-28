"use client";

import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";
import { Button, FormError } from "@/components/ui";
import { api } from "@/lib/api/client";
import { attempt } from "@/lib/api/errors";
import type { ResearchNote } from "@/lib/api/types";
import { leaveTo } from "@/lib/leave";
import { useHydrated } from "@/lib/use-hydrated";

function Area({
  id,
  label,
  hint,
  value,
  rows,
  max,
  required,
}: {
  id: string;
  label: string;
  hint?: string;
  value: string;
  rows: number;
  max: number;
  required?: boolean;
}) {
  const hydrated = useHydrated();
  return (
    <div>
      <label htmlFor={id} className="mb-1.5 block text-sm font-medium">
        {label}
      </label>
      <textarea
        id={id}
        name={id}
        rows={rows}
        maxLength={max}
        required={required}
        readOnly={!hydrated}
        defaultValue={value}
        aria-describedby={hint ? `${id}-ayuda` : undefined}
        className="w-full rounded-lg border border-line-strong bg-bg px-3 py-2"
      />
      {hint && (
        <p id={`${id}-ayuda`} className="mt-1 text-sm text-muted">
          {hint}
        </p>
      )}
    </div>
  );
}

/** Not reset when a session is revealed: what is being written stays. */
export function Notebook({ id, note }: { id: string; note: ResearchNote | null }) {
  const router = useRouter();
  const hydrated = useHydrated();
  const [revision, setRevision] = useState(note?.revision ?? 0);
  const [busy, setBusy] = useState(false);
  const [saved, setSaved] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const text = (name: string) => String(form.get(name)).trim();
    setSaved(null);
    setError(null);
    if (!text("hipotesis")) return setError("Escribe primero tu hipótesis.");
    setBusy(true);
    const result = await attempt(
      api.POST("/api/v1/research/cases/{case_id}/notes", {
        params: { path: { case_id: id } },
        body: {
          base_revision: revision,
          hypothesis: text("hipotesis"),
          against: [text("contra1"), text("contra2")].filter(Boolean),
          observations: text("observaciones"),
        },
      }),
    );
    setBusy(false);
    if (!result.ok) {
      if (result.status === 401) leaveTo("/login?motivo=sesion");
      else setError(result.message);
    } else if (result.data) {
      setRevision(result.data.revision);
      setSaved(result.data.revision);
      router.refresh();
    }
  }

  return (
    <form method="post" onSubmit={save} className="mt-4 space-y-5">
      <Area
        id="hipotesis"
        label="Hipótesis"
        hint="Qué crees que pasará y por qué, con lo que ves ahora."
        value={note?.hypothesis ?? ""}
        rows={3}
        max={4000}
        required
      />
      <div className="grid gap-5 md:grid-cols-2">
        <Area
          id="contra1"
          label="Escenario contrario 1"
          hint="Algo que demostraría que te equivocas."
          value={note?.against[0] ?? ""}
          rows={3}
          max={2000}
        />
        <Area
          id="contra2"
          label="Escenario contrario 2"
          hint="Otra explicación posible."
          value={note?.against[1] ?? ""}
          rows={3}
          max={2000}
        />
      </div>
      <Area
        id="observaciones"
        label="Observaciones"
        value={note?.observations ?? ""}
        rows={4}
        max={10000}
      />
      <Button type="submit" disabled={busy || !hydrated}>
        Guardar notas
      </Button>
      <p role="status" className="text-sm">
        {saved !== null && `Guardado como versión ${saved}.`}
      </p>
      <FormError message={error} />
    </form>
  );
}
