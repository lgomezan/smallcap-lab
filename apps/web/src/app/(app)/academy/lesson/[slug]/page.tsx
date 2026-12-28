import { ArrowLeft, ArrowRight, Check } from "lucide-react";
import type { Metadata } from "next";
import Link from "next/link";
import { cache } from "react";
import { Breadcrumbs } from "@/components/academy/breadcrumbs";
import { LessonProgress } from "@/components/academy/lesson-progress";
import { LessonView } from "@/components/academy/lesson-view";
import { PageHeader } from "@/components/ui";
import type { LessonSummary } from "@/lib/api/types";
import { serverApi, unwrap } from "@/lib/api/server";
import { formatDate } from "@/lib/labels";

type Props = PageProps<"/academy/lesson/[slug]">;

const getLesson = cache(async (slug: string) =>
  unwrap(await (await serverApi()).GET("/api/v1/lessons/{slug}", { params: { path: { slug } } })),
);

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  return { title: (await getLesson((await params).slug)).content.title };
}

function Neighbour({ lesson, next }: { lesson: LessonSummary; next?: boolean }) {
  const Icon = next ? ArrowRight : ArrowLeft;
  return (
    <Link
      href={`/academy/lesson/${lesson.slug}`}
      className={`flex min-h-16 flex-1 items-center gap-4 rounded-xl border border-line p-4 hover:bg-raised ${
        next ? "flex-row-reverse text-right" : ""
      }`}
    >
      <Icon aria-hidden className="size-5 shrink-0 text-accent" />
      <span>
        <span className="block text-sm text-muted">
          {next ? "Siguiente" : "Anterior"} · {lesson.module_code}
        </span>
        <span className="block font-medium">{lesson.title}</span>
      </span>
    </Link>
  );
}

export default async function LessonPage({ params }: Props) {
  const { slug } = await params;
  const [lesson, progress] = await Promise.all([
    getLesson(slug),
    serverApi().then((api) => api.GET("/api/v1/me/progress")),
  ]);
  const { content } = lesson;
  const statuses = new Map(unwrap(progress).lessons.map((row) => [row.slug, row.status]));

  return (
    <>
      <Breadcrumbs
        items={[
          { href: "/academy", label: "Academy" },
          {
            href: `/academy/course/${lesson.module_code}`,
            label: `${lesson.module_code} ${lesson.module_title}`,
          },
        ]}
      />
      <div className="grid gap-12 lg:grid-cols-[minmax(0,1fr)_13rem]">
        <article className="min-w-0">
          <PageHeader title={content.title}>{content.summary}</PageHeader>
          <p className="mb-10 text-sm text-muted">
            Lección {lesson.position} de {lesson.module_lessons.length} · Unos {content.minutes}{" "}
            minutos
          </p>
          <LessonView content={content} sources={lesson.sources} />
          {lesson.terms.length > 0 && (
            <section className="mt-12 max-w-prose">
              <h2 className="text-xl">En el glosario</h2>
              <ul className="mt-4 flex flex-wrap gap-x-5 gap-y-2">
                {lesson.terms.map((term) => (
                  <li key={term.slug}>
                    <Link href={`/glossary/${term.slug}`} className="underline underline-offset-4">
                      {term.title}
                    </Link>
                  </li>
                ))}
              </ul>
            </section>
          )}
          <Link
            href={`/mentor?about=${slug}`}
            className="mt-6 inline-flex min-h-11 items-center font-medium underline underline-offset-4"
          >
            Preguntar al mentor sobre esta lección
          </Link>
          <LessonProgress key={slug} slug={slug} initial={statuses.get(slug) ?? "not_started"} />
          <p className="mt-10 max-w-prose border-t border-line pt-5 text-sm text-muted">
            Versión {lesson.version}, publicada el {formatDate(lesson.published_at)}. Texto
            redactado con ayuda de IA a partir de las fuentes citadas y pendiente de revisión por
            una persona experta. Es material educativo, no asesoramiento financiero.
          </p>
          <nav aria-label="Otras lecciones" className="mt-8 flex flex-col gap-3 sm:flex-row">
            {lesson.previous && <Neighbour lesson={lesson.previous} />}
            {lesson.next && <Neighbour lesson={lesson.next} next />}
          </nav>
        </article>
        <aside className="hidden lg:block">
          <nav aria-label="Lecciones del módulo" className="sticky top-8 text-sm">
            <p className="mb-3 font-medium">En este módulo</p>
            <ol className="border-l border-line">
              {lesson.module_lessons.map(({ slug, title }) => (
                <li key={slug}>
                  <Link
                    href={`/academy/lesson/${slug}`}
                    aria-current={slug === lesson.slug ? "page" : undefined}
                    className={`-ml-px block border-l-2 py-2 pl-4 ${
                      slug === lesson.slug
                        ? "border-accent font-medium"
                        : "border-transparent text-muted hover:text-ink"
                    }`}
                  >
                    {title}
                    {statuses.get(slug) === "completed" && (
                      <>
                        <Check aria-hidden className="ml-1.5 inline size-4 text-accent" />
                        <span className="sr-only"> (completada)</span>
                      </>
                    )}
                  </Link>
                </li>
              ))}
            </ol>
          </nav>
        </aside>
      </div>
    </>
  );
}
