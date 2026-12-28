"use client";

import { useRouter } from "next/navigation";
import { useRef, useState, type FormEvent } from "react";
import { Button, FormError } from "@/components/ui";
import { api } from "@/lib/api/client";
import { attempt } from "@/lib/api/errors";
import { leaveTo } from "@/lib/leave";
import { useHydrated } from "@/lib/use-hydrated";

const FIELDS = [
  ["reason", "Qué querías saber", "La pregunta, antes de mirar las cifras."],
  ["lesson", "Qué has aprendido", "También si salió mal, o si no demuestra nada."],
  ["next_test", "Siguiente prueba", "Una sola cosa. «Parar aquí» también vale."],
] as const;

const box = "w-full rounded-lg border border-line-strong bg-bg px-3 py-2";

export function JournalForm({
  strategy,
  version,
  runs,
  chosen,
}: {
  strategy: string;
  version: number; // when it is not about any backtest
  runs: { id: string; version: number; name: string }[];
  chosen: string;
}) {
  const router = useRouter();
  const hydrated = useHydrated();
  const form = useRef<HTMLFormElement>(null);
  const [busy, setBusy] = useState(false);
  const [saved, setSaved] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    const text = (name: string) => String(data.get(name)).trim();
    setSaved(false);
    setError(null);
    if (FIELDS.some(([name]) => !text(name))) return setError("Rellena los tres textos.");
    setBusy(true);
    const run = runs.find((one) => one.id === text("run"));
    const result = await attempt(
      api.POST("/api/v1/backtests/journal", {
        body: {
          strategy_id: strategy,
          version: run?.version ?? version,
          run_id: run?.id ?? null,
          reason: text("reason"),
          lesson: text("lesson"),
          next_test: text("next_test"),
        },
      }),
    );
    setBusy(false);
    if (result.ok) {
      form.current?.reset();
      setSaved(true);
      router.refresh();
    } else if (result.status === 401) leaveTo("/login?motivo=sesion");
    else setError(result.message);
  }

  return (
    <form ref={form} method="post" onSubmit={save} className="space-y-5">
      <div>
        <label htmlFor="run" className="mb-1.5 block text-sm font-medium">
          Backtest
        </label>
        <select
          id="run"
          name="run"
          defaultValue={chosen}
          disabled={!hydrated}
          className={`${box} min-h-11`}
        >
          <option value="">Ninguno en concreto</option>
          {runs.map((run) => (
            <option key={run.id} value={run.id}>
              {run.name}
            </option>
          ))}
        </select>
      </div>
      {FIELDS.map(([name, label, hint]) => (
        <div key={name}>
          <label htmlFor={name} className="mb-1.5 block text-sm font-medium">
            {label}
          </label>
          <textarea
            id={name}
            name={name}
            rows={3}
            maxLength={2000}
            required
            readOnly={!hydrated}
            aria-describedby={`${name}-ayuda`}
            className={box}
          />
          <p id={`${name}-ayuda`} className="mt-1 text-sm text-muted">
            {hint}
          </p>
        </div>
      ))}
      <Button type="submit" disabled={busy || !hydrated}>
        Guardar en el diario
      </Button>
      <p role="status" className="text-sm">
        {saved && "Guardado."}
      </p>
      <FormError message={error} />
    </form>
  );
}
