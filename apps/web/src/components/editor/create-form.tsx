"use client";

import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";
import { api } from "@/lib/api/client";
import { attempt } from "@/lib/api/errors";
import type { Content, Kind } from "@/lib/api/types";
import { KIND_LABELS } from "@/lib/labels";
import { leaveTo } from "@/lib/leave";
import { useHydrated } from "@/lib/use-hydrated";
import { Button, FormError, TextField } from "../ui";

/** "¿Qué es el float?" -> "que-es-el-float" */
export function slugify(title: string): string {
  return title
    .normalize("NFD")
    .replace(/\p{M}/gu, "")
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-|-$/g, "")
    .slice(0, 80)
    .replace(/-$/, "");
}

export function CreateForm({ modules }: { modules: { code: string; title: string }[] }) {
  const router = useRouter();
  const hydrated = useHydrated();
  const [kind, setKind] = useState<Kind>("lesson");
  const [module, setModule] = useState(modules[0]?.code ?? "");
  const [title, setTitle] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const inModule = kind === "lesson" || kind === "quiz";

  async function submit(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    const result = await attempt(
      api.POST("/api/v1/admin/content", {
        body: {
          slug: slugify(title),
          module_code: inModule ? module : null,
          // The API fills in every other field with an empty draft value.
          content: { kind, title } as Content,
        },
      }),
    );
    if (result.ok && result.data) {
      router.push(`/admin/content/${result.data.id}`);
      router.refresh();
      return;
    }
    setBusy(false);
    if (result.ok) return;
    if (result.status === 401) leaveTo("/login?motivo=sesion");
    else setError(result.message);
  }

  const select = "min-h-11 w-full rounded-lg border border-line-strong bg-surface px-3";
  return (
    <form method="post" onSubmit={submit} className="max-w-xl space-y-5">
      <div>
        <label htmlFor="kind" className="mb-1.5 block text-sm font-medium">
          Tipo
        </label>
        <select
          id="kind"
          className={select}
          disabled={!hydrated}
          value={kind}
          onChange={(event) => setKind(event.target.value as Kind)}
        >
          {Object.entries(KIND_LABELS).map(([value, label]) => (
            <option key={value} value={value}>
              {label}
            </option>
          ))}
        </select>
      </div>
      {inModule && (
        <div>
          <label htmlFor="module" className="mb-1.5 block text-sm font-medium">
            Módulo
          </label>
          <select
            id="module"
            className={select}
            disabled={!hydrated}
            value={module}
            onChange={(event) => setModule(event.target.value)}
          >
            {modules.map(({ code, title: name }) => (
              <option key={code} value={code}>
                {code} · {name}
              </option>
            ))}
          </select>
        </div>
      )}
      <TextField
        id="title"
        label="Título"
        hint={
          slugify(title)
            ? `Dirección: ${slugify(title)}. No se podrá cambiar después.`
            : "La dirección de la página se crea a partir del título."
        }
        required
        maxLength={200}
        disabled={!hydrated}
        value={title}
        onChange={(event) => setTitle(event.target.value)}
      />
      <FormError message={error} />
      <Button type="submit" disabled={busy || !hydrated || !slugify(title)}>
        Crear borrador
      </Button>
    </form>
  );
}
