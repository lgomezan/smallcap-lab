"use client";

import { useState } from "react";
import { positionSize, type Plan } from "@/lib/figures";
import { formatNumber, formatPercent } from "@/lib/labels";
import { useHydrated } from "@/lib/use-hydrated";
import { Figure, Results } from "./parts";

const FIELDS: { name: keyof Plan; label: string; step: string }[] = [
  { name: "account", label: "Dinero total ($)", step: "100" },
  { name: "riskPercent", label: "Riesgo aceptado (%)", step: "0.1" },
  { name: "entry", label: "Precio de entrada ($)", step: "0.01" },
  { name: "stop", label: "Stop ($)", step: "0.01" },
  { name: "open", label: "Apertura siguiente ($)", step: "0.01" },
];
const START = { account: "10000", riskPercent: "1", entry: "5", stop: "4.5", open: "3.6" };

export function PositionSize() {
  const hydrated = useHydrated();
  const [text, setText] = useState<Record<keyof Plan, string>>(START);
  const plan = Object.fromEntries(FIELDS.map(({ name }) => [name, Number(text[name])])) as Plan;
  const result = positionSize(plan);
  const largest = result ? Math.max(result.planned, result.actual, 1) : 1;

  return (
    <Figure
      title="Cuántas acciones, y qué pasa si hay un gap"
      caption="Calculadora educativa con números inventados. No incluye costes, supone que se vende a la apertura y no es una recomendación de cuánto invertir."
    >
      <div className="grid grid-cols-2 gap-4 sm:grid-cols-5">
        {FIELDS.map(({ name, label, step }) => (
          <div key={name} className="flex flex-col justify-end">
            <label htmlFor={`plan-${name}`} className="mb-1.5 block text-sm font-medium">
              {label}
            </label>
            <input
              id={`plan-${name}`}
              type="number"
              inputMode="decimal"
              min="0"
              step={step}
              value={text[name]}
              disabled={!hydrated}
              onChange={(event) => setText({ ...text, [name]: event.target.value })}
              className="min-h-11 w-full rounded-lg border border-line-strong bg-surface px-3 font-mono"
            />
          </div>
        ))}
      </div>
      {result ? (
        <>
          <Results
            items={[
              ["Acciones", formatNumber(result.shares)],
              ["Dinero invertido", `${formatNumber(result.invested)} $`],
              ["Pérdida prevista", `${formatNumber(result.planned)} $`],
              ["Pérdida con el gap", `${formatNumber(result.actual)} $`],
            ]}
          />
          <div className="space-y-3 text-sm">
            {[
              { label: "Según el plan", value: result.planned, color: "bg-line-strong" },
              { label: "Con esa apertura", value: result.actual, color: "bg-accent" },
            ].map(({ label, value, color }) => (
              <div key={label}>
                <p className="mb-1 flex justify-between gap-4">
                  <span className="text-muted">{label}</span>
                  <span className="font-mono">{formatPercent(value / plan.account)} del total</span>
                </p>
                <div
                  aria-hidden
                  className={`h-5 rounded-r ${color}`}
                  style={{ width: `${(value / largest) * 100}%` }}
                />
              </div>
            ))}
          </div>
          {result.capped && (
            <p className="text-sm">
              Por riesgo saldrían más acciones, pero no te alcanza el dinero. Aquí no se usa dinero
              prestado.
            </p>
          )}
        </>
      ) : (
        <p role="status" className="text-sm">
          Revisa los datos: todos deben ser mayores que cero y el stop tiene que estar por debajo de
          la entrada.
        </p>
      )}
    </Figure>
  );
}
