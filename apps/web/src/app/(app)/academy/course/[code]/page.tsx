import type { Metadata } from "next";
import Link from "next/link";
import { cache } from "react";
import { Breadcrumbs } from "@/components/academy/breadcrumbs";
import { buttonClass, PageHeader } from "@/components/ui";
import { serverApi, unwrap } from "@/lib/api/server";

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
  const course = await getCourse((await params).code);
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
            <span className="text-sm whitespace-nowrap text-muted">{lesson.minutes} min</span>
          </li>
        ))}
      </ol>
      {course.lessons[0] && (
        <Link
          href={`/academy/lesson/${course.lessons[0].slug}`}
          className={`${buttonClass()} mt-8`}
        >
          Empezar el módulo
        </Link>
      )}
    </>
  );
}
