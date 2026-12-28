"use client";

import { Button } from "@/components/ui";
import { newCondition, type ConditionForm, type Measure } from "@/lib/strategy";

export const box =
  "min-h-11 w-full min-w-0 rounded-lg border border-line-strong bg-bg px-3 disabled:opacity-60";

const FIELDS: [string, string][] = [
  ["open", "Apertura"],
  ["high", "Máximo"],
  ["low", "Mínimo"],
  ["close", "Cierre"],
  ["volume", "Volumen"],
];

export function Choose({
  label,
  value,
  options,
  onChange,
}: {
  label: string;
  value: string;
  options: [string, string][];
  onChange: (value: string) => void;
}) {
  return (
    <label className="block min-w-0 text-sm">
      <span className="mb-1.5 block font-medium">{label}</span>
      <select value={value} onChange={(e) => onChange(e.target.value)} className={box}>
        <option value="">Elige…</option>
        {options.map(([key, text]) => (
          <option key={key} value={key}>
            {text}
          </option>
        ))}
      </select>
    </label>
  );
}

export function Amount({
  label,
  hint,
  value,
  onChange,
}: {
  label: string;
  hint?: string;
  value: string;
  onChange: (value: string) => void;
}) {
  return (
    <label className="block min-w-0 text-sm">
      <span className="mb-1.5 block font-medium">{label}</span>
      <input
        inputMode="decimal"
        autoComplete="off"
        maxLength={24}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        className={`${box} font-mono`}
      />
      {hint && <span className="mt-1.5 block text-muted">{hint}</span>}
    </label>
  );
}

function MeasureFields({
  name,
  measure,
  number,
  onChange,
}: {
  name: string;
  measure: Measure;
  /** The unit of a fixed number, if one can go here. */
  number?: string;
  onChange: (measure: Measure) => void;
}) {
  const set = (part: Partial<Measure>) => onChange({ ...measure, ...part });
  const kinds: [string, string][] = [
    ["bar", "El dato de una sesión"],
    ["rolling", "Un resumen de varias sesiones"],
    ["change", "El cambio del cierre"],
  ];
  if (number) kinds.push(["number", "Un número fijo"]);
  return (
    <fieldset className="space-y-3">
      <legend className="sr-only">{name}</legend>
      <Choose
        label={name}
        value={measure.kind}
        options={kinds}
        onChange={(kind) => set({ kind: kind as Measure["kind"] })}
      />
      {measure.kind === "bar" && (
        <div className="grid grid-cols-2 gap-3">
          <Choose
            label="Dato"
            value={measure.field}
            options={FIELDS}
            onChange={(field) => set({ field })}
          />
          <Amount
            label="De hace (sesiones)"
            hint="0 es la que acaba de cerrar"
            value={measure.sessionsAgo}
            onChange={(sessionsAgo) => set({ sessionsAgo })}
          />
        </div>
      )}
      {measure.kind === "rolling" && (
        <div className="grid grid-cols-2 gap-3">
          <Choose
            label="Resumen"
            value={measure.summary}
            options={[
              ["max", "El más alto"],
              ["min", "El más bajo"],
              ["mean", "La media"],
            ]}
            onChange={(summary) => set({ summary })}
          />
          <Choose
            label="Dato"
            value={measure.field}
            options={FIELDS}
            onChange={(field) => set({ field })}
          />
          <Amount
            label="Sesiones"
            value={measure.sessions}
            onChange={(sessions) => set({ sessions })}
          />
          <Amount
            label="Multiplicado por"
            value={measure.times}
            onChange={(times) => set({ times })}
          />
          <div className="col-span-2">
            <Choose
              label="¿Cuenta la sesión que acaba de cerrar?"
              value={measure.includesToday}
              options={[
                ["no", "No, solo las anteriores"],
                ["yes", "Sí, es la última de ellas"],
              ]}
              onChange={(value) => set({ includesToday: value as Measure["includesToday"] })}
            />
          </div>
        </div>
      )}
      {measure.kind === "change" && (
        <Amount
          label="En cuántas sesiones"
          value={measure.sessions}
          onChange={(sessions) => set({ sessions })}
        />
      )}
      {measure.kind === "number" && (
        <Amount
          label={`Valor (${number ?? "sin unidad"})`}
          value={measure.value}
          onChange={(value) => set({ value })}
        />
      )}
    </fieldset>
  );
}

const unit = (left: Measure) =>
  left.kind === "change" ? "%" : left.field === "volume" ? "acciones" : "USD";

export function Conditions({
  rules,
  max,
  onChange,
}: {
  rules: ConditionForm[];
  max: number;
  onChange: (rules: ConditionForm[]) => void;
}) {
  const change = (id: number, part: Partial<ConditionForm>) =>
    onChange(rules.map((rule) => (rule.id === id ? { ...rule, ...part } : rule)));
  return (
    <div className="space-y-4">
      {rules.map((rule, index) => (
        <div
          key={rule.id}
          role="group"
          aria-label={`Condición ${index + 1}`}
          className="rounded-lg border border-line p-4"
        >
          <div className="mb-3 flex items-center justify-between gap-3">
            <h3 className="font-medium">Condición {index + 1}</h3>
            <button
              type="button"
              onClick={() => onChange(rules.filter((other) => other.id !== rule.id))}
              className="min-h-11 text-sm underline underline-offset-4 disabled:opacity-60"
            >
              Quitar<span className="sr-only"> la condición {index + 1}</span>
            </button>
          </div>
          <div className="grid items-start gap-5 md:grid-cols-[1fr_11rem_1fr]">
            <MeasureFields
              name="Qué se mide"
              measure={rule.left}
              onChange={(left) => change(rule.id, { left })}
            />
            <Choose
              label="Comparación"
              value={rule.op}
              options={[
                ["gt", "Mayor que"],
                ["gte", "Mayor o igual"],
                ["lt", "Menor que"],
                ["lte", "Menor o igual"],
              ]}
              onChange={(op) => change(rule.id, { op })}
            />
            <MeasureFields
              name="Con qué se compara"
              measure={rule.right}
              number={unit(rule.left)}
              onChange={(right) => change(rule.id, { right })}
            />
          </div>
        </div>
      ))}
      {rules.length < max && (
        <Button variant="secondary" onClick={() => onChange([...rules, newCondition()])}>
          Añadir condición
        </Button>
      )}
    </div>
  );
}
