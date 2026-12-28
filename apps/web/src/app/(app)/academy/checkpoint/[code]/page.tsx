import type { Metadata } from "next";
import { AttemptList } from "@/components/academy/attempt-list";
import { Breadcrumbs } from "@/components/academy/breadcrumbs";
import { QuizForm } from "@/components/academy/quiz-form";
import { PageHeader } from "@/components/ui";
import { serverApi, unwrap } from "@/lib/api/server";

export const metadata: Metadata = { title: "Test" };

export default async function QuizPage({ params }: PageProps<"/academy/checkpoint/[code]">) {
  const module_code = (await params).code;
  const api = await serverApi();
  const [quizResult, attemptsResult] = await Promise.all([
    api.GET("/api/v1/quizzes/{module_code}", { params: { path: { module_code } } }),
    api.GET("/api/v1/me/quiz-attempts", { params: { query: { module_code } } }),
  ]);
  const quiz = unwrap(quizResult);
  const attempts = unwrap(attemptsResult);

  return (
    <>
      <Breadcrumbs
        items={[
          { href: "/academy", label: "Academy" },
          { href: `/academy/course/${module_code}`, label: `${module_code} ${quiz.module_title}` },
        ]}
      />
      <PageHeader title={quiz.title}>{quiz.summary}</PageHeader>
      <p className="mb-10 max-w-prose text-sm text-muted">
        No hay nota de corte ni límite de tiempo. Al terminar verás la explicación de cada
        respuesta, y puedes repetirlo cuando quieras.
      </p>
      <QuizForm quiz={quiz} />
      {attempts.length > 0 && (
        <section className="mt-14 max-w-prose">
          <h2 className="text-lg">Tus intentos anteriores</h2>
          <AttemptList attempts={attempts} />
        </section>
      )}
    </>
  );
}
