"use client";

import { CircleCheck } from "lucide-react";
import { useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { api } from "@/lib/api/client";
import { attempt } from "@/lib/api/errors";
import type { LessonStatus } from "@/lib/api/types";
import { leaveTo } from "@/lib/leave";
import { useHydrated } from "@/lib/use-hydrated";
import { Button, FormError } from "../ui";

/** Opening the lesson saves it as started; only the learner decides that it is completed. */
export function LessonProgress({ slug, initial }: { slug: string; initial: LessonStatus }) {
  const router = useRouter();
  const hydrated = useHydrated();
  const [completed, setCompleted] = useState(initial === "completed");
  const [checked, setChecked] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const opened = useRef(false);

  useEffect(() => {
    if (initial !== "not_started" || opened.current) return;
    opened.current = true;
    // If this fails nothing is lost: completing the lesson saves it anyway.
    void attempt(
      api.PUT("/api/v1/me/lessons/{slug}/progress", {
        params: { path: { slug } },
        body: { status: "in_progress" },
      }),
    );
  }, [initial, slug]);

  async function change(complete: boolean) {
    const params = { path: { slug } };
    setBusy(true);
    setError(null);
    const result = complete
      ? await attempt(
          api.PUT("/api/v1/me/lessons/{slug}/progress", { params, body: { status: "completed" } }),
        )
      : await attempt(api.DELETE("/api/v1/me/lessons/{slug}/progress", { params }));
    setBusy(false);
    if (result.ok) {
      setCompleted(complete);
      setChecked(false);
      router.refresh();
    } else if (result.status === 401) leaveTo("/login?motivo=sesion");
    else setError(result.message);
  }

  return (
    <section
      aria-label="Tu avance"
      className="mt-12 max-w-prose space-y-4 rounded-xl border border-line bg-surface p-5"
    >
      <div role="status">
        {completed && (
          <p className="flex items-center gap-2 font-medium">
            <CircleCheck aria-hidden className="size-5 text-accent" />
            Lección completada
          </p>
        )}
      </div>
      {completed ? (
        <Button variant="secondary" disabled={busy || !hydrated} onClick={() => change(false)}>
          Quitar la marca
        </Button>
      ) : (
        <>
          <label className="flex cursor-pointer items-start gap-3">
            <input
              type="checkbox"
              className="mt-1.5 accent-(--accent)"
              checked={checked}
              disabled={!hydrated}
              onChange={(event) => setChecked(event.target.checked)}
            />
            He leído la lección y he hecho el ejercicio
          </label>
          <Button disabled={busy || !checked} onClick={() => change(true)}>
            Marcar como completada
          </Button>
        </>
      )}
      <FormError message={error} />
    </section>
  );
}
