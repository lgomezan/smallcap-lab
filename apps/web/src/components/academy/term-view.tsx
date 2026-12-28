import { TriangleAlert } from "lucide-react";
import Link from "next/link";
import type { LessonSummary, Source, TermContent, TermSummary } from "@/lib/api/types";
import { Tag } from "../ui";
import { Markdown } from "./markdown";
import { SourceList } from "./source-list";

export function TermLinks({ terms }: { terms: TermSummary[] }) {
  return (
    <ul className="mt-3 divide-y divide-line border-y border-line">
      {terms.map((term) => (
        <li key={term.slug} className="py-3">
          <Link
            href={`/glossary/${term.slug}`}
            className="font-medium underline underline-offset-4"
          >
            {term.title}
          </Link>
          <p className="mt-0.5 text-sm text-muted">{term.summary}</p>
        </li>
      ))}
    </ul>
  );
}

/** Everything below the title. The editor preview renders exactly this, without the links. */
export function TermView({
  content,
  sources,
  related = [],
  lessons = [],
}: {
  content: TermContent;
  sources: Source[];
  related?: TermSummary[];
  lessons?: LessonSummary[];
}) {
  return (
    <div className="max-w-prose space-y-9">
      {content.aliases.length > 0 && (
        <p className="text-sm text-muted">También lo verás como: {content.aliases.join(" · ")}</p>
      )}
      <section>
        <h2 className="mb-3 text-lg">Con más detalle</h2>
        <Markdown>{content.advanced}</Markdown>
      </section>
      {content.formula && (
        <section>
          <h2 className="text-lg">Fórmula</h2>
          <p className="mt-3 border-l-2 border-accent pl-4 font-medium">{content.formula}</p>
        </section>
      )}
      <section>
        <div className="mb-3 flex flex-wrap items-center gap-3">
          <h2 className="text-lg">Ejemplo</h2>
          <Tag>SINTÉTICO/DEMO</Tag>
        </div>
        <Markdown>{content.example}</Markdown>
      </section>
      <section className="rounded-xl border border-line-strong p-5">
        <h2 className="mb-2 flex items-center gap-2 text-lg">
          <TriangleAlert aria-hidden className="size-5 text-accent" />
          Ten cuidado
        </h2>
        <Markdown>{content.risk_note}</Markdown>
      </section>
      {lessons.length > 0 && (
        <section>
          <h2 className="text-lg">Dónde se explica</h2>
          <ul className="mt-3 space-y-2">
            {lessons.map((lesson) => (
              <li key={lesson.slug}>
                <span className="mr-3 font-mono text-sm text-accent">{lesson.module_code}</span>
                <Link
                  href={`/academy/lesson/${lesson.slug}`}
                  className="underline underline-offset-4"
                >
                  {lesson.title}
                </Link>
              </li>
            ))}
          </ul>
        </section>
      )}
      {related.length > 0 && (
        <section>
          <h2 className="text-lg">Términos relacionados</h2>
          <TermLinks terms={related} />
        </section>
      )}
      <section>
        <h2 className="text-lg">Fuentes</h2>
        <SourceList sources={sources} />
      </section>
    </div>
  );
}
