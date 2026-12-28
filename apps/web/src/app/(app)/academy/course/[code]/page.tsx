import type { Metadata } from "next";
import Link from "next/link";
import { cache } from "react";
import { Breadcrumbs } from "@/components/academy/breadcrumbs";
import { buttonClass, PageHeader, Tag } from "@/components/ui";
import { serverApi, unwrap } from "@/lib/api/server";
import { STATUS_LABELS } from "@/lib/labels";

type Props = PageProps<"/academy/course/[code]">;

const getCourse = cache(async (module_code: string) =>
  unwrap(
    await (
      await serverApi()
    ).GET("/api/v1/courses/{module_code}", { params: { path: { module_code } } }),
  ),
);

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  return { title: (await getCourse((await params).code)).title };
}

export default async function CoursePage({ params }: Props) {
  const { code } = await params;
  const [course, result] = await Promise.all([
    getCourse(code),
    serverApi().then((api) => api.GET("/api/v1/me/progress")),
  ]);
  const progress = unwrap(result);
  const quiz = progress.modules.find((module) => module.code === code)?.quiz;
  const statuses = new Map(progress.lessons.map((row) => [row.slug, row.status]));
  const pending = course.lessons.find(({ slug }) => statuses.get(slug) !== "completed");
  const started = course.lessons.some(({ slug }) => statuses.get(slug) !== "not_started");
  const minutes = course.lessons.reduce((sum, lesson) => sum + lesson.minutes, 0);

  return (
    <>
      <Breadcrumbs items={[{ href: "/academy", label: "Academy" }]} />
      <PageHeader title={course.title}>{course.summary}</PageHeader>
      <p className="text-sm text-muted">
        Módulo {course.code} · {course.lessons.length}{" "}
        {course.lessons.length === 1 ? "lección" : "lecciones"} · Unos {minutes} minutos
        {course.suggested_before && ` · Mejor después de ${course.suggested_before}`}
      </p>
      <ol className="mt-6 border-t border-line">
        {course.lessons.map((lesson, index) => (
          <li key={lesson.slug} className="flex gap-5 border-b border-line py-5">
            <span className="font-mono text-sm leading-6 text-accent">{index + 1}</span>
            <div className="min-w-0 flex-1">
              <h2 className="text-base">
                <Link
                  href={`/academy/lesson/${lesson.slug}`}
                  className="underline underline-offset-4"
                >
                  {lesson.title}
                </Link>
              </h2>
              <p className="mt-1 text-sm text-muted">{lesson.summary}</p>
            </div>
            <div className="flex flex-col items-end gap-2 text-sm whitespace-nowrap text-muted">
              {lesson.minutes} min
              <Tag>{STATUS_LABELS[statuses.get(lesson.slug) ?? "not_started"]}</Tag>
            </div>
          </li>
        ))}
        {quiz && (
          <li className="flex gap-5 border-b border-line py-5">
            <span className="font-mono text-sm leading-6 text-accent">
              {course.lessons.length + 1}
            </span>
            <div className="min-w-0 flex-1">
              <h2 className="text-base">
                <Link href={`/academy/checkpoint/${code}`} className="underline underline-offset-4">
                  {quiz.title}
                </Link>
              </h2>
              <p className="mt-1 text-sm text-muted">
                {quiz.questions} preguntas con explicación. Puedes hacerlo cuando quieras y
                repetirlo.
              </p>
            </div>
            <div>
              <Tag>
                {quiz.attempts > 0
                  ? `Último: ${quiz.last_score} de ${quiz.last_total}`
                  : "Sin hacer"}
              </Tag>
            </div>
          </li>
        )}
      </ol>
      {pending ? (
        <Link href={`/academy/lesson/${pending.slug}`} className={`${buttonClass()} mt-8`}>
          {started ? "Continuar el módulo" : "Empezar el módulo"}
        </Link>
      ) : (
        quiz && (
          <Link href={`/academy/checkpoint/${code}`} className={`${buttonClass()} mt-8`}>
            {quiz.attempts > 0 ? "Repetir el test" : "Hacer el test"}
          </Link>
        )
      )}
    </>
  );
}
