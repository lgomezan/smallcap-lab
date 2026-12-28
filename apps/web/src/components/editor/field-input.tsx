"use client";

import type { LessonSummary, Source } from "@/lib/api/types";
import type { Field } from "./fields";

export type Value = string | number | string[] | null | undefined;
type Choice = { id: string; label: string };

const BOX = "w-full rounded-lg border border-line-strong bg-surface px-3";

function CheckList({
  legend,
  choices,
  value,
  onChange,
}: {
  legend: string;
  choices: Choice[];
  value: string[];
  onChange: (value: string[]) => void;
}) {
  return (
    <fieldset>
      <legend className="mb-1.5 text-sm font-medium">
        {legend} ({value.length})
      </legend>
      <div
        tabIndex={0}
        role="group"
        aria-label={`Lista: ${legend}`}
        className="max-h-64 overflow-y-auto rounded-lg border border-line-strong bg-surface p-3"
      >
        {choices.length === 0 && <p className="text-sm text-muted">No hay ninguna todavía.</p>}
        {choices.map(({ id, label }) => (
          <label key={id} className="flex min-h-9 cursor-pointer items-start gap-3 py-1.5 text-sm">
            <input
              type="checkbox"
              className="mt-1 accent-(--accent)"
              checked={value.includes(id)}
              onChange={(event) =>
                onChange(event.target.checked ? [...value, id] : value.filter((v) => v !== id))
              }
            />
            {label}
          </label>
        ))}
      </div>
    </fieldset>
  );
}

export function FieldInput({
  field,
  value,
  sources,
  lessons,
  onChange,
}: {
  field: Field;
  value: Value;
  sources: Source[];
  lessons: Pick<LessonSummary, "slug" | "title">[];
  onChange: (value: Value) => void;
}) {
  if (field.type === "sources" || field.type === "lessons") {
    const choices =
      field.type === "sources"
        ? sources.map((s) => ({ id: s.id, label: `${s.title} — ${s.publisher}` }))
        : lessons.map((l) => ({ id: l.slug, label: l.title }));
    return (
      <CheckList
        legend={field.label}
        choices={choices}
        value={value as string[]}
        onChange={onChange}
      />
    );
  }

  const id = `field-${field.name}`;
  const shared = {
    id,
    "aria-describedby": field.hint ? `${id}-hint` : undefined,
  };
  const text = value ?? "";
  let control;
  if (field.type === "prose" || field.type === "lines") {
    const lines = Array.isArray(value);
    control = (
      <textarea
        {...shared}
        rows={field.name === "body" ? 22 : 6}
        maxLength={20_000}
        className={`${BOX} py-2 text-sm leading-6`}
        value={lines ? value.join("\n") : text}
        onChange={(event) => onChange(lines ? event.target.value.split("\n") : event.target.value)}
      />
    );
  } else if (field.type === "choice") {
    control = (
      <select
        {...shared}
        className={`${BOX} min-h-11`}
        value={text as string}
        onChange={(event) => onChange(event.target.value || null)}
      >
        {field.options?.map(([option, label]) => (
          <option key={option} value={option}>
            {label}
          </option>
        ))}
      </select>
    );
  } else {
    const types = { line: "text", url: "url", date: "date", number: "number" } as const;
    control = (
      <input
        {...shared}
        type={types[field.type]}
        maxLength={field.type === "url" ? 500 : 400}
        className={`${BOX} min-h-11`}
        value={text as string | number}
        onChange={({ target }) => {
          if (field.type === "number") onChange(target.value === "" ? "" : target.valueAsNumber);
          else onChange(field.type === "date" ? target.value || null : target.value);
        }}
      />
    );
  }
  return (
    <div>
      <label htmlFor={id} className="mb-1.5 block text-sm font-medium">
        {field.label}
      </label>
      {control}
      {field.hint && (
        <p id={`${id}-hint`} className="mt-1.5 text-sm text-muted">
          {field.hint}
        </p>
      )}
    </div>
  );
}
