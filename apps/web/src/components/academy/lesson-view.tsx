import { TriangleAlert } from "lucide-react";
import { LessonFigure } from "@/components/figures";
import type { LessonContent, Source } from "@/lib/api/types";
import { Tag } from "../ui";
import { Markdown } from "./markdown";
import { SourceList } from "./source-list";

function Heading({ children, demo = false }: { children: string; demo?: boolean }) {
  return (
    <div className="mb-4 flex flex-wrap items-center gap-3">
      <h2 className="text-xl">{children}</h2>
      {demo && <Tag>SINTÉTICO/DEMO</Tag>}
    </div>
  );
}

/** Everything below the title. The editor preview renders exactly this. */
export function LessonView({ content, sources }: { content: LessonContent; sources: Source[] }) {
  return (
    <div className="space-y-12">
      <section className="border-l-2 border-accent pl-5">
        <h2 className="text-base">Al terminar podrás</h2>
        <ul className="mt-2 list-disc space-y-1 pl-5 text-muted">
          {content.objectives.map((objective) => (
            <li key={objective}>{objective}</li>
          ))}
        </ul>
      </section>

      <Markdown>{content.body}</Markdown>

      {content.figure && <LessonFigure name={content.figure} />}

      <section>
        <Heading demo>Ejemplo</Heading>
        <Markdown>{content.example}</Markdown>
      </section>

      <section className="rounded-xl border border-line-strong p-5 sm:p-6">
        <h2 className="mb-3 flex items-center gap-2 text-xl">
          <TriangleAlert aria-hidden className="size-5 text-accent" />
          Error frecuente
        </h2>
        <Markdown>{content.mistake}</Markdown>
      </section>

      <section>
        <Heading demo>Ejercicio</Heading>
        <Markdown>{content.exercise}</Markdown>
        <details className="mt-5 rounded-xl border border-line bg-surface px-5">
          <summary className="flex min-h-12 cursor-pointer items-center font-medium">
            Ver la solución
          </summary>
          <div className="pb-5">
            <Markdown>{content.solution}</Markdown>
          </div>
        </details>
      </section>

      <section>
        <Heading>Qué recordar</Heading>
        <ul className="max-w-prose list-disc space-y-2 pl-5">
          {content.takeaways.map((takeaway) => (
            <li key={takeaway}>{takeaway}</li>
          ))}
        </ul>
      </section>

      <section>
        <Heading>Fuentes</Heading>
        <SourceList sources={sources} />
      </section>
    </div>
  );
}
