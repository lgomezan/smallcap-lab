"use client";

import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";
import { api } from "@/lib/api/client";
import { attempt } from "@/lib/api/errors";
import type { Source } from "@/lib/api/types";
import { CONTENT_LEVELS } from "@/lib/labels";
import { leaveTo } from "@/lib/leave";
import { useHydrated } from "@/lib/use-hydrated";
import { Button, FormError } from "../ui";
import { slugify } from "./create-form";
import { FieldInput, type Value } from "./field-input";
import type { Field } from "./fields";

const FIELDS: Field[] = [
  { name: "title", label: "Título de la página", type: "line" },
  { name: "publisher", label: "Quién la publica", type: "line" },
  { name: "url", label: "Dirección", type: "url", hint: "Debe empezar por https://" },
  { name: "topic", label: "Tema", type: "line" },
  { name: "level", label: "Nivel", type: "choice", options: Object.entries(CONTENT_LEVELS) },
  {
    name: "language",
    label: "Idioma",
    type: "choice",
    options: [
      ["en", "Inglés"],
      ["es", "Español"],
    ],
  },
  {
    name: "published_on",
    label: "Fecha que muestra la página",
    type: "date",
    hint: "Déjala vacía si no aparece ninguna.",
  },
  { name: "checked_on", label: "Fecha en la que la has leído", type: "date" },
  { name: "small_cap_note", label: "Utilidad para Small Caps", type: "line" },
  { name: "rights", label: "Derechos de uso", type: "line" },
];

const EMPTY: Omit<Source, "id"> = {
  title: "",
  publisher: "",
  url: "",
  topic: "",
  level: "beginner",
  language: "en",
  published_on: null,
  checked_on: "",
  small_cap_note: "",
  rights: "Enlace y resumen propio; no se reproduce el contenido.",
};

export function SourceForm({ sources }: { sources: Source[] }) {
  const router = useRouter();
  const hydrated = useHydrated();
  const [selected, setSelected] = useState("");
  const [values, setValues] = useState(EMPTY);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [saved, setSaved] = useState(false);

  function select(id: string) {
    setSelected(id);
    setValues(sources.find((source) => source.id === id) ?? EMPTY);
    setError(null);
    setSaved(false);
  }

  async function submit(event: FormEvent) {
    event.preventDefault();
    setError(null);
    setSaved(false);
    const id = selected || slugify(`${values.publisher} ${values.title}`);
    if (!selected && sources.some((source) => source.id === id)) {
      setError("Esa fuente ya existe. Elígela en la lista para corregirla.");
      return;
    }
    if (!id || !values.url || !values.checked_on || !values.topic) {
      setError("Completa al menos el título, quién la publica, la dirección, el tema y la fecha.");
      return;
    }
    setBusy(true);
    const result = await attempt(
      api.PUT("/api/v1/admin/sources/{source_id}", {
        params: { path: { source_id: id } },
        body: values,
      }),
    );
    setBusy(false);
    if (!result.ok) {
      if (result.status === 401) leaveTo("/login?motivo=sesion");
      else setError(result.message);
      return;
    }
    setSelected(id);
    setSaved(true);
    router.refresh();
  }

  return (
    <form method="post" onSubmit={submit} className="max-w-xl space-y-5">
      <div>
        <label htmlFor="source" className="mb-1.5 block text-sm font-medium">
          Fuente
        </label>
        <select
          id="source"
          className="min-h-11 w-full rounded-lg border border-line-strong bg-surface px-3"
          value={selected}
          disabled={!hydrated}
          onChange={(event) => select(event.target.value)}
        >
          <option value="">Añadir una nueva</option>
          {sources.map((source) => (
            <option key={source.id} value={source.id}>
              {source.publisher}: {source.title}
            </option>
          ))}
        </select>
      </div>
      <fieldset disabled={!hydrated} className="min-w-0 space-y-5">
        {FIELDS.map((field) => (
          <FieldInput
            key={field.name}
            field={field}
            value={values[field.name as keyof typeof values] as Value}
            sources={[]}
            items={[]}
            onChange={(value) => setValues({ ...values, [field.name]: value })}
          />
        ))}
      </fieldset>
      <FormError message={error} />
      <Button type="submit" disabled={busy || !hydrated}>
        Guardar fuente
      </Button>
      <p role="status" className="text-sm">
        {saved && "Fuente guardada. Los cambios se ven en todo lo que la cita."}
      </p>
    </form>
  );
}
