"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { api } from "@/lib/api/client";
import { attempt } from "@/lib/api/errors";
import type { Content, ItemDetail, ItemSummary, Source } from "@/lib/api/types";
import { formatDateTime } from "@/lib/labels";
import { leaveTo } from "@/lib/leave";
import { useHydrated } from "@/lib/use-hydrated";
import { LessonView } from "../academy/lesson-view";
import { QuizReview } from "../academy/quiz-review";
import { ResourceView } from "../academy/resource-view";
import { TermView } from "../academy/term-view";
import { Button, FormError, Tag } from "../ui";
import { FieldInput, type Value } from "./field-input";
import { cleanContent, fieldLabel, FIELDS } from "./fields";

const STATES = { draft: "Borrador", published: "Publicada", retired: "Retirada" } as const;

export function ContentEditor({
  initial,
  sources,
  items,
}: {
  initial: ItemDetail;
  sources: Source[];
  items: ItemSummary[];
}) {
  const router = useRouter();
  const hydrated = useHydrated();
  const [item, setItem] = useState(initial);
  const [content, setContent] = useState<Content>(initial.latest.content);
  const [preview, setPreview] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState("");

  const dirty = JSON.stringify(content) !== JSON.stringify(item.latest.content);
  const hasDraft = item.draft_version !== null;
  const { missing } = item.latest;
  const path = { item_id: item.id };
  const disabled = busy || !hydrated;

  useEffect(() => {
    if (!dirty) return;
    const warn = (event: BeforeUnloadEvent) => event.preventDefault();
    window.addEventListener("beforeunload", warn);
    return () => window.removeEventListener("beforeunload", warn);
  }, [dirty]);

  async function send<T>(call: Parameters<typeof attempt<T>>[0]) {
    setBusy(true);
    setError(null);
    setMessage("");
    const result = await attempt(call);
    setBusy(false);
    if (result.ok) return result;
    if (result.status === 401) leaveTo("/login?motivo=sesion");
    else setError(result.message);
    return null;
  }

  function show(next: ItemDetail | undefined, text: string) {
    if (!next) return;
    setItem(next);
    setContent(next.latest.content);
    setMessage(text);
    router.refresh();
  }

  async function save() {
    const body = { content: cleanContent(content) };
    const result = await send(
      api.PUT("/api/v1/admin/content/{item_id}/draft", { params: { path }, body }),
    );
    if (result) show(result.data, "Borrador guardado. Quienes estudian no lo ven todavía.");
  }

  async function publish() {
    if (!window.confirm("Se mostrará a todas las cuentas. ¿Publicar esta versión?")) return;
    const body = { version: item.latest.number };
    const result = await send(
      api.POST("/api/v1/admin/content/{item_id}/publish", { params: { path }, body }),
    );
    if (result) show(result.data, "Publicado.");
  }

  async function unpublish() {
    if (item.published_version === null) return;
    if (!window.confirm("Dejará de verse, pero no se borra. ¿Retirarlo?")) return;
    const body = { version: item.published_version };
    const result = await send(
      api.POST("/api/v1/admin/content/{item_id}/unpublish", { params: { path }, body }),
    );
    if (result) show(result.data, "Retirado. El texto se conserva en el historial.");
  }

  async function discard() {
    if (!window.confirm("El borrador se borrará y no se podrá recuperar. ¿Descartarlo?")) return;
    const result = await send(
      api.DELETE("/api/v1/admin/content/{item_id}/draft", { params: { path } }),
    );
    if (!result) return;
    if (item.versions.length === 1) {
      router.push("/admin/content");
      router.refresh();
      return;
    }
    const fresh = await send(api.GET("/api/v1/admin/content/{item_id}", { params: { path } }));
    if (fresh) show(fresh.data, "Borrador descartado.");
  }

  async function restore(number: number) {
    if (dirty && !window.confirm("Perderás los cambios sin guardar. ¿Continuar?")) return;
    const result = await send(
      api.GET("/api/v1/admin/content/{item_id}/versions/{number}", {
        params: { path: { ...path, number } },
      }),
    );
    if (!result?.data) return;
    setContent(result.data.content);
    setMessage(`Texto de la versión ${number} cargado. Guárdalo como borrador para usarlo.`);
  }

  const change = (name: string, value: Value) =>
    setContent((current) => ({ ...current, [name]: value }) as Content);

  const publicPath = {
    lesson: `/academy/lesson/${item.slug}`,
    platform: `/academy/resources/${item.slug}`,
    person: `/academy/resources/${item.slug}`,
    term: `/glossary/${item.slug}`,
    quiz: `/academy/checkpoint/${item.module_code}`,
  }[item.kind];
  const clean = cleanContent(content);
  const cited = sources.filter((source) => clean.source_ids.includes(source.id));

  return (
    <div className="space-y-8">
      <div className="space-y-4 rounded-xl border border-line bg-surface p-5">
        <div className="flex flex-wrap items-center gap-2">
          <Tag>
            {item.published_version === null
              ? "Sin publicar"
              : `Publicada: versión ${item.published_version}`}
          </Tag>
          {hasDraft && <Tag>{`Borrador: versión ${item.draft_version}`}</Tag>}
          {dirty && <Tag>Cambios sin guardar</Tag>}
        </div>
        {hasDraft && missing.length > 0 && (
          <p className="text-sm">
            Para publicar falta: {missing.map((name) => fieldLabel(item.kind, name)).join(", ")}.
          </p>
        )}
        <div className="flex flex-wrap gap-3">
          <Button onClick={save} disabled={disabled || !dirty}>
            Guardar borrador
          </Button>
          <Button variant="secondary" onClick={() => setPreview(!preview)} disabled={!hydrated}>
            {preview ? "Volver a editar" : "Vista previa"}
          </Button>
          {hasDraft && (
            <>
              <Button
                variant="secondary"
                onClick={publish}
                disabled={disabled || dirty || missing.length > 0}
              >
                Publicar
              </Button>
              <Button variant="secondary" onClick={discard} disabled={disabled}>
                Descartar borrador
              </Button>
            </>
          )}
          {item.published_version !== null && (
            <>
              <Button variant="secondary" onClick={unpublish} disabled={disabled}>
                Retirar
              </Button>
              <Link
                href={publicPath}
                className="inline-flex min-h-11 items-center text-sm font-medium underline underline-offset-4"
              >
                Ver lo publicado
              </Link>
            </>
          )}
        </div>
        <FormError message={error} />
        <p role="status" className="text-sm">
          {message}
        </p>
      </div>

      {preview ? (
        <section aria-label="Vista previa">
          <h2 className="text-3xl">{clean.title || "Sin título"}</h2>
          <p className="mt-3 mb-8 max-w-prose text-muted">{clean.summary}</p>
          {clean.kind === "lesson" && <LessonView content={clean} sources={cited} />}
          {clean.kind === "term" && <TermView content={clean} sources={cited} />}
          {clean.kind === "quiz" && (
            <QuizReview
              questions={clean.questions.map((question) => ({
                ...question,
                lesson: items.find((other) => other.slug === question.lesson_slug),
              }))}
            />
          )}
          {(clean.kind === "platform" || clean.kind === "person") && (
            <ResourceView content={clean} sources={cited} />
          )}
        </section>
      ) : (
        <fieldset disabled={!hydrated} className="max-w-3xl min-w-0 space-y-6">
          {FIELDS[item.kind].map((field) => (
            <FieldInput
              key={field.name}
              field={field}
              value={(content as unknown as Record<string, Value>)[field.name]}
              sources={sources}
              items={items}
              onChange={(value) => change(field.name, value)}
            />
          ))}
        </fieldset>
      )}

      <section>
        <h2 className="text-lg">Historial</h2>
        <ul className="mt-3 max-w-3xl divide-y divide-line border-y border-line">
          {item.versions.map((version) => (
            <li
              key={version.number}
              className="flex flex-wrap items-center gap-x-4 gap-y-2 py-3 text-sm"
            >
              <span className="min-w-0 flex-1 basis-60">
                Versión {version.number} · {STATES[version.state]}
                <span className="block text-muted">
                  {formatDateTime(version.updated_at)}
                  {version.from_seed && " · Incluida con el proyecto"}
                </span>
              </span>
              {version.number !== item.latest.number && (
                <Button
                  variant="secondary"
                  disabled={disabled}
                  onClick={() => restore(version.number)}
                >
                  Cargar el texto
                </Button>
              )}
            </li>
          ))}
        </ul>
      </section>
    </div>
  );
}
