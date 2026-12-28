import type { Metadata } from "next";
import Link from "next/link";
import type { ReactNode } from "react";
import { SourceList } from "@/components/academy/source-list";
import { AcademyTabs } from "@/components/academy/tabs";
import { Notice, PageHeader } from "@/components/ui";
import type { PersonContent, PlatformContent, Source } from "@/lib/api/types";
import { serverApi, unwrap } from "@/lib/api/server";
import { CONTENT_LEVELS, formatDate } from "@/lib/labels";

export const metadata: Metadata = { title: "Recursos y referentes" };

type Entry<T> = { slug: string; content: T };
type Row<T> = [label: string, value: (content: T) => ReactNode];

const bullets = (items: string[]) => (
  <ul className="list-disc space-y-1 pl-4">
    {items.map((item) => (
      <li key={item}>{item}</li>
    ))}
  </ul>
);
const reviewed = ({ checked_on }: { checked_on?: string | null }) =>
  checked_on ? formatDate(checked_on) : "Sin revisar";

const PLATFORM_ROWS: Row<PlatformContent>[] = [
  ["Tipo", (c) => c.category],
  ["Nivel", (c) => CONTENT_LEVELS[c.level]],
  ["Para quién", (c) => c.audience],
  ["Precio y licencia", (c) => c.pricing],
  ["En Small Caps", (c) => c.small_caps],
  ["Revisado", reviewed],
];
const PERSON_ROWS: Row<PersonContent>[] = [
  ["Familia de estrategia", (c) => c.strategy_family],
  ["Nivel", (c) => CONTENT_LEVELS[c.level]],
  ["Reglas observables", (c) => bullets(c.observable_rules)],
  ["A criterio de cada uno", (c) => bullets(c.discretionary)],
  ["En Small Caps", (c) => c.small_caps],
  ["Revisado", reviewed],
];

function Comparison<T extends { title: string }>({
  label,
  entries,
  rows,
}: {
  label: string;
  entries: Entry<T>[];
  rows: Row<T>[];
}) {
  return (
    <div
      tabIndex={0}
      role="region"
      aria-label={label}
      className="mt-5 overflow-x-auto rounded-xl border border-line bg-surface"
    >
      <table className="w-full text-left text-sm">
        <thead>
          <tr className="border-b border-line-strong">
            <td className="w-32 min-w-28" />
            {entries.map(({ slug, content }) => (
              <th key={slug} scope="col" className="min-w-48 p-4 align-bottom text-base">
                <Link href={`/academy/resources/${slug}`} className="underline underline-offset-4">
                  {content.title}
                </Link>
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map(([name, value]) => (
            <tr key={name} className="border-b border-line last:border-b-0">
              <th scope="row" className="p-4 align-top font-medium text-muted">
                {name}
              </th>
              {entries.map(({ slug, content }) => (
                <td key={slug} className="p-4 align-top">
                  {value(content)}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function byTopic(sources: Source[]): [string, Source[]][] {
  const topics = new Map<string, Source[]>();
  for (const source of sources) {
    topics.set(source.topic, [...(topics.get(source.topic) ?? []), source]);
  }
  return [...topics];
}

export default async function ResourcesPage() {
  const library = unwrap(await (await serverApi()).GET("/api/v1/academy/resources"));
  const platforms = library.resources.flatMap(({ slug, content }) =>
    content.kind === "platform" ? [{ slug, content }] : [],
  );
  const people = library.resources.flatMap(({ slug, content }) =>
    content.kind === "person" ? [{ slug, content }] : [],
  );
  const section = "text-2xl";

  return (
    <>
      <PageHeader title="Recursos y referentes">
        Herramientas externas y formas de operar conocidas, con lo que ofrecen y lo que no. Aparecer
        aquí no es una recomendación.
      </PageHeader>
      <AcademyTabs />
      <Notice>
        SmallCap Lab no está conectado a ninguna de estas herramientas ni cobra por mencionarlas. El
        orden no es una clasificación.
      </Notice>
      <div className="mt-10 space-y-14">
        {platforms.length > 0 && (
          <section>
            <h2 className={section}>Herramientas</h2>
            <Comparison
              label="Comparativa de herramientas"
              entries={platforms}
              rows={PLATFORM_ROWS}
            />
          </section>
        )}
        {people.length > 0 && (
          <section>
            <h2 className={section}>Personas y metodologías</h2>
            <p className="mt-2 max-w-prose text-muted">
              Son ideas para estudiar, no modelos que copiar. Las ganancias que cada cual dice haber
              obtenido están en su ficha, marcadas como no verificadas.
            </p>
            <Comparison label="Comparativa de metodologías" entries={people} rows={PERSON_ROWS} />
          </section>
        )}
        <section>
          <h2 className={section}>Fuentes para seguir aprendiendo</h2>
          <p className="mt-2 max-w-prose text-muted">
            Las que citan las lecciones y las fichas. La mayoría está en inglés.
          </p>
          {library.sources.length === 0 ? (
            <p className="mt-5">Todavía no hay fuentes publicadas.</p>
          ) : (
            <div className="mt-5 border-t border-line">
              {byTopic(library.sources).map(([topic, sources]) => (
                <details key={topic} className="border-b border-line">
                  <summary className="flex min-h-12 cursor-pointer items-center gap-3 font-medium">
                    {topic}
                    <span className="text-sm font-normal text-muted">{sources.length}</span>
                  </summary>
                  <div className="pb-4">
                    <SourceList sources={sources} detailed />
                  </div>
                </details>
              ))}
            </div>
          )}
        </section>
      </div>
    </>
  );
}
