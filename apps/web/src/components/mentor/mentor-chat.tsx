"use client";

import { useEffect, useState, type FormEvent } from "react";
import { api } from "@/lib/api/client";
import { attempt } from "@/lib/api/errors";
import type { Exchange, Level, MentorOverview } from "@/lib/api/types";
import { CONTENT_LEVELS } from "@/lib/labels";
import { leaveTo } from "@/lib/leave";
import { useHydrated } from "@/lib/use-hydrated";
import { Button, FormError } from "../ui";
import { ExchangeView } from "./exchange-view";

const BOX = "w-full rounded-lg border border-line-strong bg-surface px-3";
const LEVELS: Level[] = ["beginner", "intermediate", "advanced"];

export function MentorChat({
  overview,
  initial,
  defaultLevel,
}: {
  overview: MentorOverview;
  initial: Exchange[];
  defaultLevel: Level;
}) {
  const hydrated = useHydrated();
  const [exchanges, setExchanges] = useState(initial);
  const [question, setQuestion] = useState("");
  const [level, setLevel] = useState(defaultLevel);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [announcement, setAnnouncement] = useState("");
  const [newest, setNewest] = useState<string | null>(null);

  // The answer appears below the form, off screen on a phone: take the reader to it.
  useEffect(() => {
    if (newest) document.getElementById(newest)?.focus();
  }, [newest]);

  function fail(result: { status: number; message: string }) {
    if (result.status === 401) leaveTo("/login?motivo=sesion");
    else setError(result.message);
  }

  async function ask(text: string) {
    if (text.trim().length < 3) {
      setError("Escribe una pregunta de al menos tres letras.");
      return;
    }
    setBusy(true);
    setError(null);
    setAnnouncement("Buscando en la Academy…");
    const result = await attempt(
      api.POST("/api/v1/mentor/chat", {
        body: { question: text, about: overview.about?.slug ?? null, level },
      }),
    );
    setBusy(false);
    setAnnouncement("");
    if (!result.ok) {
      fail(result); // the question stays in the box, ready to try again
      return;
    }
    const exchange = result.data;
    if (!exchange) return;
    setExchanges((previous) => [exchange, ...previous]);
    // Keep what was typed while waiting for this answer.
    setQuestion((current) => (current === text ? "" : current));
    setNewest(exchange.id);
  }

  async function clear() {
    if (!window.confirm("¿Borrar todas tus preguntas? No se pueden recuperar.")) return;
    setBusy(true);
    setError(null);
    const result = await attempt(api.DELETE("/api/v1/me/mentor-exchanges"));
    setBusy(false);
    if (result.ok) {
      setExchanges([]);
      setAnnouncement("Preguntas borradas.");
    } else fail(result);
  }

  return (
    <>
      <form
        method="post"
        noValidate
        className="mt-8 space-y-4"
        onSubmit={(event: FormEvent) => {
          event.preventDefault();
          void ask(question);
        }}
      >
        <div>
          <label htmlFor="question" className="mb-1.5 block font-medium">
            Tu pregunta
          </label>
          <textarea
            id="question"
            rows={3}
            disabled={!hydrated}
            maxLength={500}
            className={`${BOX} py-2`}
            value={question}
            onChange={(event) => setQuestion(event.target.value)}
          />
        </div>
        {overview.ai_enabled && (
          <div>
            <label htmlFor="level" className="mb-1.5 block text-sm font-medium">
              Nivel de la explicación
            </label>
            <select
              id="level"
              disabled={!hydrated}
              className={`${BOX} min-h-11`}
              value={level}
              onChange={(event) => setLevel(event.target.value as Level)}
            >
              {LEVELS.map((value) => (
                <option key={value} value={value}>
                  {CONTENT_LEVELS[value]}
                </option>
              ))}
            </select>
          </div>
        )}
        <FormError message={error} />
        <Button type="submit" disabled={busy || !hydrated}>
          {busy ? "Buscando…" : "Preguntar"}
        </Button>
        <p role="status" className="sr-only">
          {announcement}
        </p>
      </form>

      {overview.suggestions.length > 0 && (
        <section className="mt-8" aria-label="Preguntas sugeridas">
          <h2 className="text-base">Por ejemplo</h2>
          <ul className="mt-3 flex flex-wrap gap-2">
            {overview.suggestions.map((suggestion) => (
              <li key={suggestion}>
                <Button
                  variant="secondary"
                  disabled={busy || !hydrated}
                  onClick={() => ask(suggestion)}
                >
                  {suggestion}
                </Button>
              </li>
            ))}
          </ul>
        </section>
      )}

      <section className="mt-12 space-y-10" aria-label="Tus preguntas">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h2 className="text-xl">Tus preguntas</h2>
          {exchanges.length > 0 && (
            <Button variant="secondary" disabled={busy || !hydrated} onClick={clear}>
              Borrar mis preguntas
            </Button>
          )}
        </div>
        {exchanges.length === 0 && (
          <p className="text-muted">
            Todavía no has preguntado nada. Solo tú verás lo que preguntes.
          </p>
        )}
        {exchanges.map((exchange) => (
          <ExchangeView key={exchange.id} exchange={exchange} />
        ))}
      </section>
    </>
  );
}
