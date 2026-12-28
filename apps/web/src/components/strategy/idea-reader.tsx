"use client";

import { useState } from "react";
import { Button, FormError } from "@/components/ui";
import { api } from "@/lib/api/client";
import { attempt } from "@/lib/api/errors";
import type { StrategyIdea, StrategyProposal } from "@/lib/api/types";
import { leaveTo } from "@/lib/leave";

/** Each rule is added by the person, one at a time. Nothing goes in by itself. */
export function IdeaReader({
  text,
  onAdd,
}: {
  text: string;
  onAdd: (proposal: StrategyProposal) => void;
}) {
  const [idea, setIdea] = useState<StrategyIdea | null>(null);
  const [added, setAdded] = useState<string[]>([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function read() {
    if (!text.trim()) return setError("Escribe primero tu hipótesis.");
    setBusy(true);
    setError(null);
    const result = await attempt(api.POST("/api/v1/strategies/ideas", { body: { text } }));
    setBusy(false);
    if (result.ok) {
      setIdea(result.data ?? null);
      setAdded([]);
    } else if (result.status === 401) leaveTo("/login?motivo=sesion");
    else setError(result.message);
  }

  const offer = (proposal: StrategyProposal) => {
    const key = proposal.target + proposal.text;
    const done = added.includes(key);
    return (
      <li key={key} className="flex flex-wrap items-center justify-between gap-3 py-2">
        <span className="min-w-0 flex-1 basis-56">
          <span className="text-muted">{proposal.target === "entry" ? "Entrada" : "Salida"}: </span>
          {proposal.text}
        </span>
        <Button
          variant="secondary"
          disabled={done}
          aria-label={`${done ? "Añadida" : "Añadir"}: ${proposal.text}`}
          onClick={() => {
            onAdd(proposal);
            setAdded([...added, key]);
          }}
        >
          {done ? "Añadida" : "Añadir"}
        </Button>
      </li>
    );
  };
  const empty = idea && !idea.understood.length && !idea.doubts.length && !idea.refused.length;

  return (
    <div className="rounded-lg border border-line p-4">
      <h3 className="font-medium">Buscar reglas en tu hipótesis</h3>
      <p className="mt-1 mb-3 max-w-prose text-sm text-muted">
        Reconoce frases habituales con patrones fijos, sin IA. Lo que no esté claro vuelve como
        pregunta, y tú decides qué añadir.
      </p>
      <Button variant="secondary" disabled={busy} onClick={read}>
        Buscar reglas
      </Button>
      <FormError message={error} />
      <div role="status" className="space-y-5 text-sm">
        {empty && (
          <p className="mt-4">
            No he reconocido ninguna regla. Puedes escribirlas tú en los pasos siguientes.
          </p>
        )}
        {idea && idea.understood.length > 0 && (
          <div className="mt-4">
            <p className="font-medium">Reglas exactas</p>
            <ul className="divide-y divide-line">
              {idea.understood.map((u) => offer(u.proposal))}
            </ul>
          </div>
        )}
        {idea?.doubts.map((doubt) => (
          <div key={doubt.question} className="mt-4">
            <p>
              <strong>«{doubt.quote}»</strong> no es una regla. {doubt.question}
            </p>
            <ul className="divide-y divide-line">{doubt.options.map(offer)}</ul>
          </div>
        ))}
        {idea && idea.refused.length > 0 && (
          <div className="mt-4">
            <p className="font-medium">No se puede hacer aquí</p>
            <ul className="mt-1 list-disc space-y-1 pl-5">
              {idea.refused.map((refused) => (
                <li key={refused.quote + refused.reason}>
                  «{refused.quote}»: {refused.reason}
                </li>
              ))}
            </ul>
          </div>
        )}
      </div>
    </div>
  );
}
