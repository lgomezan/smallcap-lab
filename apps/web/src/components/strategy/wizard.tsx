"use client";

import { useRouter } from "next/navigation";
import { useEffect, useRef, useState, type ReactNode } from "react";
import { Amount, box, Choose, Conditions } from "@/components/strategy/conditions";
import { IdeaReader } from "@/components/strategy/idea-reader";
import { Checks, RuleChanges, RuleLines } from "@/components/strategy/rules";
import { Button, FormError } from "@/components/ui";
import { api } from "@/lib/api/client";
import { attempt } from "@/lib/api/errors";
import type {
  DatasetSummary,
  StrategyDefinition,
  StrategyOrigin,
  StrategyProposal,
  StrategyReview,
  StrategyRules,
} from "@/lib/api/types";
import { formatDate, INSTRUMENT_TYPES } from "@/lib/labels";
import { leaveTo } from "@/lib/leave";
import {
  conditionForm,
  EMPTY,
  locate,
  readRules,
  split,
  STEPS,
  toDefinition,
  type StepId,
  type StrategyForm,
} from "@/lib/strategy";
import { useHydrated } from "@/lib/use-hydrated";

type Target =
  | { mode: "create"; origin: StrategyOrigin }
  | { mode: "version"; strategyId: string; base: number };

export function StrategyWizard({
  target,
  rules,
  hypothesis = "",
  datasets,
}: {
  target: Target;
  /** To start from. Without them, everything is still to be decided. */
  rules?: StrategyRules | StrategyDefinition;
  hypothesis?: string;
  datasets: DatasetSummary[];
}) {
  const router = useRouter();
  const hydrated = useHydrated();
  const [form, setForm] = useState<StrategyForm>(() =>
    rules ? readRules(rules) : { ...EMPTY, hypothesis },
  );
  const [step, setStep] = useState<StepId>("metadata");
  const [fromIdea, setFromIdea] = useState(false);
  const [dirty, setDirty] = useState(false);
  const [review, setReview] = useState<StrategyReview | null>(null);
  const [read, setRead] = useState(false);
  const [reason, setReason] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const heading = useRef<HTMLHeadingElement>(null);
  const moved = useRef(false);

  useEffect(() => {
    if (moved.current) heading.current?.focus();
  }, [step]);

  useEffect(() => {
    if (!dirty) return;
    const warn = (event: BeforeUnloadEvent) => event.preventDefault();
    window.addEventListener("beforeunload", warn);
    return () => window.removeEventListener("beforeunload", warn);
  }, [dirty]);

  const set = (part: Partial<StrategyForm>) => {
    setForm((now) => ({ ...now, ...part }));
    setDirty(true);
  };
  const text = (name: keyof StrategyForm) => ({
    value: form[name] as string,
    onChange: (value: string) => set({ [name]: value }),
  });

  function fail(status: number, message: string) {
    if (status !== 401) return setError(message);
    setDirty(false);
    leaveTo("/login?motivo=sesion");
  }

  async function go(next: StepId) {
    moved.current = true;
    setStep(next);
    setError(null);
    setReview(null);
    setRead(false);
    if (next !== "review") return;
    setBusy(true);
    const against =
      target.mode === "version" ? { strategy_id: target.strategyId, version: target.base } : null;
    const result = await attempt(
      api.POST("/api/v1/strategies/review", {
        body: { definition: toDefinition(form), against },
      }),
    );
    setBusy(false);
    if (result.ok) setReview(result.data ?? null);
    else fail(result.status, result.message);
  }

  async function save() {
    if (target.mode === "version" && !reason.trim())
      return setError("Explica por qué cambias las reglas.");
    setBusy(true);
    setError(null);
    // Without problems in the review, it is a definition. The server checks it again.
    const blank = target.mode === "create" && target.origin.kind === "blank";
    const definition = toDefinition(form) as unknown as StrategyDefinition;
    const result = await attempt(
      target.mode === "create"
        ? api.POST("/api/v1/strategies", {
            body: {
              definition,
              reviewed: true,
              origin: blank && fromIdea ? { kind: "idea" } : target.origin,
            },
          })
        : api.POST("/api/v1/strategies/{strategy_id}/versions", {
            params: { path: { strategy_id: target.strategyId } },
            body: { base_version: target.base, definition, reviewed: true, reason },
          }),
    );
    if (result.ok && result.data) {
      setDirty(false);
      router.push(`/strategies/${result.data.id}`);
      return router.refresh();
    }
    setBusy(false);
    if (!result.ok) fail(result.status, result.message);
  }

  function add({ target: where, condition, max_sessions, minimum_close }: StrategyProposal) {
    setFromIdea(true);
    if (condition) set({ [where]: [...form[where], conditionForm(condition)] });
    else if (max_sessions) set({ maxSessions: String(max_sessions) });
    else if (minimum_close) set({ minimumClose: String(minimum_close) });
  }

  const index = STEPS.findIndex((s) => s.id === step);
  const dataset = datasets.find((d) => d.snapshot_id === form.snapshot);
  const unchanged = review?.changes?.length === 0;

  const steps: Record<StepId, ReactNode> = {
    metadata: (
      <>
        <LongText label="Nombre" rows={1} max={80} {...text("title")} />
        <LongText
          label="Hipótesis"
          hint="Qué crees que ocurre y por qué. Tiene que poder resultar falsa."
          rows={4}
          max={4000}
          {...text("hypothesis")}
        />
        <LongText
          label="Se descarta si"
          hint="Qué resultado te haría abandonar la idea. Decídelo ahora, antes de ver ninguno."
          rows={3}
          max={2000}
          {...text("refutedIf")}
        />
        <IdeaReader text={form.hypothesis} onAdd={add} />
      </>
    ),
    universe: (
      <>
        <div className="grid gap-5 sm:grid-cols-2">
          <Boxes
            legend="Bolsas"
            options={[
              ["NASDAQ", "NASDAQ"],
              ["NYSE", "NYSE"],
            ]}
            chosen={form.exchanges}
            onChange={(exchanges) => set({ exchanges })}
          />
          <Boxes
            legend="Instrumentos"
            options={Object.entries(INSTRUMENT_TYPES)}
            chosen={form.types}
            onChange={(types) => set({ types })}
          />
        </div>
        <p className="text-sm text-muted">Los límites que dejes vacíos no se aplican.</p>
        <Grid>
          <Amount label="Cierre mínimo (USD)" {...text("minimumClose")} />
          <Amount label="Capitalización mínima (USD)" {...text("capMinimum")} />
          <Amount label="Capitalización máxima (USD)" {...text("capMaximum")} />
          <Amount label="Dinero negociado mínimo (USD)" {...text("dollarVolume")} />
          <Amount
            label="Media de cuántas sesiones"
            hint="Las anteriores a la señal"
            {...text("dollarSessions")}
          />
        </Grid>
        <p className="text-sm text-muted">
          La capitalización es la publicada hasta cada día. Si no se conocía, la empresa queda
          fuera.
        </p>
      </>
    ),
    entry: (
      <>
        <p className="max-w-prose text-sm text-muted">
          Tienen que cumplirse todas con la sesión cerrada. La compra se hace en la apertura
          siguiente, nunca al cierre que ya se ha visto. Si ese día no hay precio, se cancela.
        </p>
        <Conditions rules={form.entry} max={8} onChange={(entry) => set({ entry })} />
      </>
    ),
    exit: (
      <>
        <p className="max-w-prose text-sm text-muted">
          Basta con que se cumpla una. Se vende en la apertura siguiente. No hay stops dentro del
          día: con datos diarios no se sabe qué precio llegó antes.
        </p>
        <Grid>
          <Amount
            label="Tiempo máximo (sesiones)"
            hint="Contando la de la compra. Es obligatorio."
            {...text("maxSessions")}
          />
          <Choose
            label="Si sale de bolsa y no se sabe cuánto se cobró"
            options={[
              ["announced_amount_or_nothing", "Suponer que no se cobró nada"],
              ["announced_amount_or_last_price", "Suponer el último precio"],
              ["announced_amount_or_stop", "Detener el backtest"],
            ]}
            {...text("delisting")}
          />
        </Grid>
        <p className="max-w-prose text-sm text-muted">
          Si los datos dicen cuánto se cobró, se usa siempre esa cifra. Si no, es un supuesto tuyo:
          no cobrar nada es lo más prudente, y el último precio suele ser optimista.
        </p>
        <Conditions rules={form.exit} max={5} onChange={(exit) => set({ exit })} />
      </>
    ),
    sizing: (
      <>
        <Grid>
          <Amount label="Capital inicial (USD)" {...text("cash")} />
          <Amount label="Máximo por posición (% del patrimonio)" {...text("position")} />
          <Amount label="Posiciones a la vez" {...text("maxPositions")} />
          <Amount
            label="Límite por volumen (%)"
            hint="Del volumen medio ya conocido. Como mucho, 10."
            {...text("volume")}
          />
          <Amount label="Sesiones del volumen medio" {...text("volumeSessions")} />
          <Choose
            label="Si hay más señales que sitio"
            options={[
              ["dollar_volume", "Primero la que más dinero negocia"],
              ["instrument_id", "Un orden fijo por identificador"],
            ]}
            {...text("priority")}
          />
        </Grid>
        <label className="flex min-h-11 items-center gap-3 text-sm">
          <input
            type="checkbox"
            checked={form.usesRisk}
            onChange={(e) => set({ usesRisk: e.target.checked })}
            className="size-4 accent-accent"
          />
          Comprar menos de lo que más se mueve
        </label>
        {form.usesRisk && (
          <>
            <Grid>
              <Amount label="Riesgo orientativo (% del patrimonio)" {...text("risk")} />
              <Amount label="Sesiones del ATR" {...text("atrSessions")} />
              <Amount label="Cuántos ATR de caída" {...text("atrTimes")} />
            </Grid>
            <p className="text-sm text-muted">
              Sirve para elegir el tamaño. No limita la pérdida: un hueco puede ser mayor.
            </p>
          </>
        )}
        <p className="text-sm text-muted">Nunca hay dinero prestado ni ventas en corto.</p>
      </>
    ),
    costs: (
      <>
        <p className="max-w-prose text-sm text-muted">
          Son supuestos tuyos, no una medida del mercado. El slippage es lo que empeora el precio en
          cada compra y en cada venta.
        </p>
        <Grid>
          <Amount label="Comisión por orden (USD)" {...text("commission")} />
          <Amount label="Slippage optimista (%)" {...text("optimistic")} />
          <Amount label="Slippage base (%)" {...text("base")} />
          <Amount label="Slippage de estrés (%)" {...text("stress")} />
        </Grid>
      </>
    ),
    validation: (
      <>
        <Choose
          label="Datos"
          options={datasets.map((d) => [
            d.snapshot_id,
            `${d.source}, versión ${d.version}${d.label ? ` (${d.label})` : ""}`,
          ])}
          {...text("snapshot")}
        />
        {dataset && (
          <div className="flex flex-wrap items-center gap-4 text-sm">
            <span>
              Van del {formatDate(dataset.first_session)} al {formatDate(dataset.last_session)}.
            </span>
            <Button
              variant="secondary"
              onClick={() => set(split(dataset.first_session, dataset.last_session))}
            >
              Repartir 70 % y 30 %
            </Button>
          </div>
        )}
        <p className="max-w-prose text-sm text-muted">
          La primera parte sirve para ajustar las reglas. La segunda se guarda para una sola prueba
          al final: si la usas para ajustar, deja de demostrar nada.
        </p>
        <Grid>
          <DateField label="Inicio" {...text("start")} />
          <DateField label="Fin del ajuste" {...text("inSampleEnd")} />
          <DateField label="Inicio de la prueba final" {...text("outOfSampleStart")} />
          <DateField label="Fin" {...text("end")} />
        </Grid>
      </>
    ),
    review: (
      <>
        <p role="status" className="text-sm">
          {busy && !review && "Comprobando las reglas…"}
          {review &&
            (review.problems.length > 0
              ? "Todavía no se puede guardar: hay reglas sin definir o que no encajan."
              : "Todas las reglas están definidas. Léelas antes de guardar.")}
        </p>
        {review && review.problems.length > 0 && (
          <ul className="divide-y divide-line border-y border-line text-sm">
            {review.problems.map((problem) => {
              const place = locate(problem.path);
              const label = STEPS.find((s) => s.id === place.step)?.label;
              return (
                <li
                  key={problem.path + problem.message}
                  className="flex flex-wrap items-center justify-between gap-x-6 py-1"
                >
                  <span>
                    <strong>{place.label}:</strong> {problem.message}
                  </span>
                  <button
                    type="button"
                    onClick={() => go(place.step)}
                    className="min-h-11 underline underline-offset-4"
                  >
                    Ir a {label}
                  </button>
                </li>
              );
            })}
          </ul>
        )}
        {review && review.problems.length === 0 && (
          <>
            {review.changes && (
              <section aria-label="Cambios">
                <h3 className="mb-2 font-medium">
                  Cambios desde la versión {target.mode === "version" && target.base}
                </h3>
                <RuleChanges changes={review.changes} />
              </section>
            )}
            <Checks checks={review.checks} />
            <RuleLines lines={review.lines} />
            {!unchanged && (
              <div className="space-y-4 border-t border-line pt-5">
                {target.mode === "version" && (
                  <LongText
                    label="Por qué la cambias"
                    rows={2}
                    max={500}
                    value={reason}
                    onChange={setReason}
                  />
                )}
                <label className="flex min-h-11 items-center gap-3 text-sm">
                  <input
                    type="checkbox"
                    checked={read}
                    onChange={(e) => setRead(e.target.checked)}
                    className="size-4 shrink-0 accent-accent"
                  />
                  He leído todas las reglas y son las que quiero
                </label>
                <p className="text-sm text-muted">
                  Una versión guardada no se puede cambiar. Para corregirla se crea otra.
                </p>
                <Button disabled={!read || busy} onClick={save}>
                  Guardar versión {target.mode === "version" ? target.base + 1 : 1}
                </Button>
              </div>
            )}
          </>
        )}
      </>
    ),
  };

  return (
    <div>
      <nav aria-label="Pasos" className="mb-6">
        <ol className="flex flex-wrap gap-2">
          {STEPS.map(({ id, label }, position) => (
            <li key={id}>
              <button
                type="button"
                disabled={!hydrated || busy}
                aria-current={id === step ? "step" : undefined}
                onClick={() => go(id)}
                className={`min-h-11 rounded-lg border px-3 text-sm ${
                  id === step
                    ? "border-accent font-medium text-ink"
                    : "border-line text-muted hover:text-ink"
                }`}
              >
                {position + 1}. {label}
              </button>
            </li>
          ))}
        </ol>
      </nav>
      <section
        aria-labelledby="paso"
        className="rounded-xl border border-line bg-surface p-4 sm:p-6"
      >
        <h2 id="paso" ref={heading} tabIndex={-1} className="mb-5 text-xl outline-none">
          {STEPS[index]?.label}
        </h2>
        <fieldset disabled={!hydrated} className="min-w-0 space-y-5">
          {steps[step]}
        </fieldset>
        <div className="mt-6 space-y-4">
          <FormError message={error} />
          <div className="flex flex-wrap gap-3">
            {index > 0 && (
              <Button
                variant="secondary"
                disabled={!hydrated || busy}
                onClick={() => go(STEPS[index - 1]!.id)}
              >
                Anterior
              </Button>
            )}
            {index < STEPS.length - 1 && (
              <Button disabled={!hydrated || busy} onClick={() => go(STEPS[index + 1]!.id)}>
                Siguiente
              </Button>
            )}
          </div>
          <p className="text-sm text-muted">Nada se guarda hasta el último paso.</p>
        </div>
      </section>
    </div>
  );
}

const Grid = ({ children }: { children: ReactNode }) => (
  <div className="grid items-start gap-5 sm:grid-cols-2 lg:grid-cols-3">{children}</div>
);

function LongText({
  label,
  hint,
  value,
  rows,
  max,
  onChange,
}: {
  label: string;
  hint?: string;
  value: string;
  rows: number;
  max: number;
  onChange: (value: string) => void;
}) {
  const props = { value, maxLength: max, className: `${box} ${rows > 1 ? "py-2" : ""}` };
  return (
    <label className="block text-sm">
      <span className="mb-1.5 block font-medium">{label}</span>
      {rows > 1 ? (
        <textarea rows={rows} {...props} onChange={(e) => onChange(e.target.value)} />
      ) : (
        <input autoComplete="off" {...props} onChange={(e) => onChange(e.target.value)} />
      )}
      {hint && <span className="mt-1 block text-muted">{hint}</span>}
    </label>
  );
}

function DateField({
  label,
  value,
  onChange,
}: {
  label: string;
  value: string;
  onChange: (value: string) => void;
}) {
  return (
    <label className="block min-w-0 text-sm">
      <span className="mb-1.5 block font-medium">{label}</span>
      <input
        type="date"
        value={value}
        onChange={(e) => onChange(e.target.value)}
        className={`${box} font-mono`}
      />
    </label>
  );
}

function Boxes({
  legend,
  options,
  chosen,
  onChange,
}: {
  legend: string;
  options: [string, string][];
  chosen: string[];
  onChange: (chosen: string[]) => void;
}) {
  return (
    <fieldset>
      <legend className="mb-1 text-sm font-medium">{legend}</legend>
      <div className="flex flex-wrap gap-x-5">
        {options.map(([value, label]) => (
          <label key={value} className="flex min-h-11 items-center gap-2 text-sm">
            <input
              type="checkbox"
              checked={chosen.includes(value)}
              onChange={(e) =>
                onChange(
                  e.target.checked ? [...chosen, value] : chosen.filter((other) => other !== value),
                )
              }
              className="size-4 accent-accent"
            />
            {label}
          </label>
        ))}
      </div>
    </fieldset>
  );
}
