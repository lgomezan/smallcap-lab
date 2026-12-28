import Link from "next/link";
import { INSTRUMENT_TYPES } from "@/lib/labels";
import { FIELD_GROUPS, FIELD_NAMES, FIELDS, FLAG_LABELS, FLAGS, type Form } from "@/lib/screener";

const box = "min-h-11 rounded-lg border border-line-strong bg-bg px-3";

function Checks({
  legend,
  name,
  options,
  checked,
}: {
  legend: string;
  name: string;
  options: [string, string][];
  checked: string[];
}) {
  return (
    <fieldset>
      <legend className="mb-1 text-sm font-medium">{legend}</legend>
      <div className="flex flex-wrap gap-x-5">
        {options.map(([value, label]) => (
          <label key={value} className="flex min-h-11 items-center gap-2 text-sm">
            <input
              type="checkbox"
              name={name}
              value={value}
              defaultChecked={checked.includes(value)}
              className="size-4 accent-accent"
            />
            {label}
          </label>
        ))}
      </div>
    </fieldset>
  );
}

/** Plain fields inside the form of the date: everything goes in the address. */
export function Filters({
  form: { definition, typed },
  folded,
}: {
  form: Form;
  /** Once there is an answer it goes first; the fields stay in the form. */
  folded: boolean;
}) {
  return (
    <details open={!folded} className="w-full border-t border-line pt-2">
      <summary className="cursor-pointer py-3 font-medium">Límites y filtros</summary>
      <div className="space-y-6 pt-2 pb-3">
        <div className="grid gap-x-8 gap-y-4 sm:grid-cols-2">
          <Checks
            legend="Tipo"
            name="tipo"
            options={Object.entries(INSTRUMENT_TYPES)}
            checked={definition.instrument_types}
          />
          <Checks
            legend="Bolsa"
            name="bolsa"
            options={[
              ["NASDAQ", "NASDAQ"],
              ["NYSE", "NYSE"],
            ]}
            checked={definition.exchanges}
          />
        </div>
        {FIELD_GROUPS.map(({ title, fields }) => (
          <fieldset key={title}>
            <legend className="mb-3 font-medium">{title}</legend>
            <div className="grid gap-x-8 gap-y-5 md:grid-cols-2">
              {fields.map((field) => {
                const { param, label, unit, help, term } = FIELDS[field];
                return (
                  <div key={field} role="group" aria-labelledby={`${param}-nombre`}>
                    <p id={`${param}-nombre`} className="text-sm font-medium">
                      {label} <span className="font-normal text-muted">({unit})</span>
                    </p>
                    <div className="mt-1.5 grid grid-cols-2 gap-3">
                      {(["min", "max"] as const).map((end) => (
                        <input
                          key={end}
                          type="number"
                          step="any"
                          inputMode="decimal"
                          name={`${param}_${end}`}
                          defaultValue={typed[`${param}_${end}`]}
                          aria-label={`${label}, ${end === "min" ? "mínimo" : "máximo"}`}
                          aria-describedby={`${param}-ayuda`}
                          placeholder={end === "min" ? "Mínimo" : "Máximo"}
                          className={`${box} w-full min-w-0 font-mono placeholder:font-sans placeholder:text-muted`}
                        />
                      ))}
                    </div>
                    <p id={`${param}-ayuda`} className="mt-1.5 text-sm text-muted">
                      {help}{" "}
                      {term && (
                        <Link href={`/glossary/${term}`} className="underline underline-offset-4">
                          Qué es
                        </Link>
                      )}
                    </p>
                  </div>
                );
              })}
            </div>
          </fieldset>
        ))}
        <Checks
          legend="Dejar fuera las que tengan"
          name="sin"
          options={FLAGS.map((flag) => [flag, FLAG_LABELS[flag]])}
          checked={definition.exclude_flags ?? []}
        />
        <div className="flex flex-wrap gap-4">
          <Choice
            label="Deben cumplir"
            name="combinar"
            value={definition.match === "any" ? "alguna" : "todas"}
            options={[
              ["todas", "Todos los límites (Y)"],
              ["alguna", "Al menos uno (O)"],
            ]}
          />
          <Choice
            label="Ordenar por"
            name="orden"
            value={definition.order_by ? FIELDS[definition.order_by].param : ""}
            options={[
              ["", "Ticker"],
              ...FIELD_NAMES.map((f): [string, string] => [FIELDS[f].param, FIELDS[f].label]),
            ]}
          />
          <Choice
            label="Sentido"
            name="sentido"
            value={definition.descending ? "desc" : "asc"}
            options={[
              ["desc", "De mayor a menor"],
              ["asc", "De menor a mayor"],
            ]}
          />
        </div>
      </div>
    </details>
  );
}

function Choice({
  label,
  name,
  value,
  options,
}: {
  label: string;
  name: string;
  value: string;
  options: [string, string][];
}) {
  return (
    <div className="min-w-0">
      <label htmlFor={name} className="mb-1.5 block text-sm font-medium">
        {label}
      </label>
      <select id={name} name={name} defaultValue={value} className={`${box} w-full`}>
        {options.map(([key, text]) => (
          <option key={key} value={key}>
            {text}
          </option>
        ))}
      </select>
    </div>
  );
}
