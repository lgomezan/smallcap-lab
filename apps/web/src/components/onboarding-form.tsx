"use client";

import { useRouter } from "next/navigation";
import { useEffect, useRef, useState, type FormEvent } from "react";
import { api } from "@/lib/api/client";
import { attempt } from "@/lib/api/errors";
import { leaveTo } from "@/lib/leave";
import type { ExperienceLevel, Goal, Onboarding } from "@/lib/api/types";
import { formatDate, GOAL_LABELS, LEVEL_LABELS, weeklyTimeLabel } from "@/lib/labels";
import { useHydrated } from "@/lib/use-hydrated";
import { Button, FormError } from "./ui";

const TIME_OPTIONS = [30, 60, 120, 240, 420];
const CHOICE =
  "flex min-h-11 cursor-pointer items-start gap-3 rounded-lg border border-line p-3 hover:bg-raised has-checked:border-accent has-checked:bg-accent-soft";

const keys = <K extends string>(record: Record<K, unknown>) => Object.keys(record) as K[];

export function OnboardingForm({ initial }: { initial: Onboarding }) {
  const router = useRouter();
  const hydrated = useHydrated();
  const editing = initial.completed;
  const [level, setLevel] = useState<ExperienceLevel | null>(initial.experience_level ?? null);
  const [goals, setGoals] = useState<Goal[]>(initial.goals ?? []);
  const [minutes, setMinutes] = useState<number | null>(initial.weekly_minutes ?? null);
  const [riskRead, setRiskRead] = useState(editing);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [saved, setSaved] = useState(false);
  const here = useRef(false);
  useEffect(() => {
    here.current = true;
    return () => {
      here.current = false;
    };
  }, []);

  async function save(answers: {
    experience_level: ExperienceLevel | null;
    goals: Goal[];
    weekly_minutes: number | null;
  }) {
    setSaved(false);
    if (!riskRead) {
      setError("Antes de continuar, lee el aviso de riesgos y marca la casilla.");
      return;
    }
    setBusy(true);
    setError(null);
    const result = await attempt(
      api.PUT("/api/v1/me/onboarding", {
        body: { ...answers, locale: "es", risk_acknowledged: true },
      }),
    );
    setBusy(false);
    if (!result.ok) {
      if (result.status === 401) leaveTo("/login?motivo=sesion");
      else setError(result.message);
      return;
    }
    if (editing) {
      setSaved(true);
      router.refresh();
    } else if (here.current) {
      // Whoever has already gone somewhere else is not brought back.
      router.push("/app");
      router.refresh();
    }
  }

  function submit(event: FormEvent) {
    event.preventDefault();
    void save({ experience_level: level, goals, weekly_minutes: minutes });
  }

  const times = [...new Set([...TIME_OPTIONS, ...(minutes ? [minutes] : [])])].sort(
    (a, b) => a - b,
  );

  return (
    <form method="post" onSubmit={submit} className="max-w-2xl space-y-9">
      <fieldset disabled={!hydrated}>
        <legend className="mb-3 text-lg font-semibold">¿Desde dónde partes?</legend>
        <div className="grid gap-2 sm:grid-cols-2">
          {keys(LEVEL_LABELS).map((value) => (
            <label key={value} className={CHOICE}>
              <input
                type="radio"
                name="level"
                className="mt-1 accent-(--accent)"
                checked={level === value}
                onChange={() => setLevel(value)}
              />
              <span>
                <span className="block font-medium">{LEVEL_LABELS[value].label}</span>
                <span className="block text-sm text-muted">{LEVEL_LABELS[value].hint}</span>
              </span>
            </label>
          ))}
        </div>
      </fieldset>

      <fieldset disabled={!hydrated}>
        <legend className="mb-3 text-lg font-semibold">¿Qué quieres conseguir?</legend>
        <div className="grid gap-2 sm:grid-cols-2">
          {keys(GOAL_LABELS).map((value) => (
            <label key={value} className={CHOICE}>
              <input
                type="checkbox"
                className="mt-1 accent-(--accent)"
                checked={goals.includes(value)}
                onChange={(event) =>
                  setGoals(
                    event.target.checked ? [...goals, value] : goals.filter((g) => g !== value),
                  )
                }
              />
              {GOAL_LABELS[value]}
            </label>
          ))}
        </div>
      </fieldset>

      <div className="grid gap-6 sm:grid-cols-2">
        <div>
          <label htmlFor="weekly" className="mb-2 block text-lg font-semibold">
            ¿Cuánto tiempo tienes?
          </label>
          <select
            id="weekly"
            disabled={!hydrated}
            value={minutes ?? ""}
            onChange={(event) => setMinutes(event.target.value ? Number(event.target.value) : null)}
            className="min-h-11 w-full rounded-lg border border-line-strong bg-surface px-3"
          >
            <option value="">Sin decidir</option>
            {times.map((value) => (
              <option key={value} value={value}>
                {weeklyTimeLabel(value)}
              </option>
            ))}
          </select>
        </div>
        <div>
          <p className="mb-2 text-lg font-semibold">Idioma</p>
          <p className="flex min-h-11 items-center text-muted">Español, el único por ahora</p>
        </div>
      </div>

      <section aria-labelledby="risk-title" className="rounded-xl border border-line-strong p-5">
        <h2 id="risk-title" className="text-lg">
          Lee esto antes de empezar
        </h2>
        <ul className="mt-3 list-disc space-y-2 pl-5 text-sm">
          <li>
            Las Small Caps pueden caer con fuerza en un solo día y ser difíciles de vender cuando lo
            necesitas.
          </li>
          <li>
            Son terreno habitual de ampliaciones de capital que diluyen al accionista y de esquemas
            de manipulación.
          </li>
          <li>Que una estrategia funcionara en el pasado no indica que vaya a ganar dinero.</li>
          <li>
            SmallCap Lab es una herramienta educativa: no da recomendaciones de inversión ni envía
            órdenes.
          </li>
        </ul>
        {editing && initial.risk_acknowledged_at ? (
          <p className="mt-4 text-sm text-muted">
            Confirmaste su lectura el {formatDate(initial.risk_acknowledged_at)}.
          </p>
        ) : (
          <label className="mt-4 flex min-h-11 cursor-pointer items-center gap-3 font-medium">
            <input
              type="checkbox"
              className="size-5 accent-(--accent)"
              checked={riskRead}
              disabled={!hydrated}
              onChange={(event) => setRiskRead(event.target.checked)}
            />
            He leído y entiendo estos riesgos
          </label>
        )}
      </section>

      <div className="space-y-4">
        <FormError message={error} />
        <div className="flex flex-wrap gap-3">
          <Button type="submit" disabled={busy || !hydrated}>
            {busy ? "Guardando…" : editing ? "Guardar cambios" : "Guardar y continuar"}
          </Button>
          {!editing && (
            <Button
              variant="secondary"
              disabled={busy || !hydrated}
              onClick={() => save({ experience_level: null, goals: [], weekly_minutes: null })}
            >
              Omitir preguntas
            </Button>
          )}
        </div>
        <p role="status" className="text-sm">
          {saved && "Cambios guardados."}
        </p>
      </div>
    </form>
  );
}
