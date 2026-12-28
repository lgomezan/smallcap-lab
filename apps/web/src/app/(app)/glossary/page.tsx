import { Search } from "lucide-react";
import type { Metadata } from "next";
import Form from "next/form";
import Link from "next/link";
import { TermLinks } from "@/components/academy/term-view";
import { buttonClass, PageHeader } from "@/components/ui";
import type { TermSummary } from "@/lib/api/types";
import { serverApi, unwrap } from "@/lib/api/server";

export const metadata: Metadata = { title: "Glosario" };

const initial = (term: TermSummary) =>
  term.title.normalize("NFD").replace(/\p{M}/gu, "").charAt(0).toUpperCase();

export default async function GlossaryPage({ searchParams }: PageProps<"/glossary">) {
  const { q } = await searchParams;
  const query = (typeof q === "string" ? q : "").trim().slice(0, 80);
  const { items, total } = unwrap(
    await (await serverApi()).GET("/api/v1/glossary", { params: { query: { q: query } } }),
  );
  const letters = [...new Set(items.map(initial))];

  return (
    <>
      <PageHeader title="Glosario">
        Los términos de las lecciones, con una definición corta, un ejemplo inventado y lo que
        conviene vigilar. Puedes buscarlos en español o en inglés.
      </PageHeader>
      <Form action="/glossary" role="search" className="flex max-w-xl gap-3">
        <label htmlFor="q" className="sr-only">
          Buscar un término
        </label>
        <input
          key={query}
          id="q"
          name="q"
          type="search"
          maxLength={80}
          defaultValue={query}
          placeholder="Por ejemplo, float"
          className="min-h-11 min-w-0 flex-1 rounded-lg border border-line-strong bg-surface px-3 placeholder:text-muted"
        />
        <button type="submit" className={buttonClass()}>
          <Search aria-hidden className="size-4" />
          Buscar
        </button>
      </Form>
      <p role="status" className="mt-4 text-sm text-muted">
        {total} {total === 1 ? "término" : "términos"}
        {query && ` para «${query}»`}
        {query && (
          <>
            {" · "}
            <Link href="/glossary" className="underline underline-offset-4">
              Ver todos
            </Link>
          </>
        )}
      </p>
      {query && total === 0 && (
        <p className="mt-6">No hay ningún término con esas palabras. Prueba con otra más corta.</p>
      )}
      {!query && total === 0 && <p className="mt-6">Todavía no hay ningún término publicado.</p>}
      <div className="mt-8 max-w-3xl space-y-8">
        {query
          ? // Search results keep their order: matches in the name first.
            items.length > 0 && <TermLinks terms={items} />
          : letters.map((letter) => (
              <section key={letter} aria-label={`Términos con ${letter}`}>
                <h2 className="font-mono text-sm text-accent">{letter}</h2>
                <TermLinks terms={items.filter((term) => initial(term) === letter)} />
              </section>
            ))}
      </div>
    </>
  );
}
