import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { Breadcrumbs } from "@/components/academy/breadcrumbs";
import { QuizReview } from "@/components/academy/quiz-review";
import { buttonClass, PageHeader } from "@/components/ui";
import { serverApi, unwrap } from "@/lib/api/server";
import { formatDateTime } from "@/lib/labels";

export const metadata: Metadata = { title: "Resultado del test" };

export default async function AttemptPage({
  params,
}: PageProps<"/academy/checkpoint/[code]/[attempt]">) {
  const { code, attempt: attempt_id } = await params;
  const attempt = unwrap(
    await (
      await serverApi()
    ).GET("/api/v1/me/quiz-attempts/{attempt_id}", { params: { path: { attempt_id } } }),
  );
  if (attempt.module_code !== code) notFound();
  const missed = attempt.answers.filter((answer) => answer.chosen !== answer.correct);
  const lessons = new Map(missed.flatMap(({ lesson }) => (lesson ? [[lesson.slug, lesson]] : [])));

  return (
    <>
      <Breadcrumbs
        items={[
          { href: "/academy", label: "Academy" },
          { href: `/academy/course/${code}`, label: `${code} ${attempt.module_title}` },
          { href: `/academy/checkpoint/${code}`, label: attempt.title },
        ]}
      />
      <PageHeader title={`${attempt.score} de ${attempt.total} aciertos`}>
        {attempt.title} · {formatDateTime(attempt.created_at)}
      </PageHeader>

      {lessons.size > 0 ? (
        <section className="mb-10 max-w-prose">
          <h2 className="text-lg">Qué repasar</h2>
          <ul className="mt-3 list-disc space-y-1 pl-5">
            {[...lessons.values()].map((lesson) => (
              <li key={lesson.slug}>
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
      ) : (
        missed.length === 0 && <p className="mb-10">Has acertado todas las preguntas.</p>
      )}

      <h2 className="mb-5 text-xl">Respuestas y explicación</h2>
      <QuizReview questions={attempt.answers} />

      <div className="mt-12 flex flex-wrap gap-3">
        <Link href="/app" className={buttonClass()}>
          Ver mi siguiente paso
        </Link>
        <Link href={`/academy/checkpoint/${code}`} className={buttonClass("secondary")}>
          Repetir el test
        </Link>
      </div>
      <p className="mt-10 max-w-prose border-t border-line pt-5 text-sm text-muted">
        Un buen resultado indica que recuerdas estas ideas, no que vayas a ganar dinero. Corregido
        con la versión {attempt.version} del test.
      </p>
    </>
  );
}
