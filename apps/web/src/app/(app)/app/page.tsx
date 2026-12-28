import type { Metadata } from "next";
import Link from "next/link";
import { AttemptList } from "@/components/academy/attempt-list";
import { ProgressBar } from "@/components/academy/progress-bar";
import { buttonClass, Card, PageHeader } from "@/components/ui";
import type { Dashboard } from "@/lib/api/types";
import { serverApi, unwrap } from "@/lib/api/server";
import { GOAL_LABELS, LEVEL_LABELS, weeklyTimeLabel } from "@/lib/labels";

export const metadata: Metadata = { title: "Inicio" };

type Step = { title: string; text: string; href: string; action: string };

const NO_LESSONS: Step = {
  title: "Tu plan está listo. Las lecciones, todavía no",
  text: "Ahora mismo no hay ninguna lección publicada. Mientras tanto puedes ver el temario completo.",
  href: "/academy",
  action: "Ver el temario",
};

function nextStep({ next_action, next_lesson, next_quiz, progress }: Dashboard): Step {
  if (next_action === "complete_onboarding")
    return {
      title: "Cuéntanos desde dónde partes",
      text: "Son tres preguntas opcionales y un aviso de riesgos. Podrás cambiar tus respuestas cuando quieras.",
      href: "/onboarding",
      action: "Empezar",
    };
  if (next_action === "take_quiz") {
    const quiz = progress.modules.find((module) => module.code === next_quiz)?.quiz;
    return {
      title: quiz?.title ?? "Test del módulo",
      text: "Has terminado las lecciones de este módulo. Comprueba qué recuerdas: puedes repetirlo las veces que quieras.",
      href: `/academy/checkpoint/${next_quiz}`,
      action: "Hacer el test",
    };
  }
  if (next_action === "all_done")
    return {
      title: "Has terminado todo lo publicado",
      text: "Puedes repetir los tests o repasar cualquier lección. Los demás módulos todavía no existen.",
      href: "/academy",
      action: "Ver los módulos",
    };
  if (!next_lesson) return NO_LESSONS;
  return {
    title: next_lesson.title,
    text: `${next_lesson.summary} Se lee en unos ${next_lesson.minutes} minutos.`,
    href: `/academy/lesson/${next_lesson.slug}`,
    action: next_action === "start_learning" ? "Abrir la lección" : "Continuar",
  };
}

export default async function DashboardPage() {
  const data = unwrap(await (await serverApi()).GET("/api/v1/me/learning-dashboard"));
  const step = nextStep(data);
  const { onboarding, progress } = data;

  return (
    <>
      <PageHeader title="Inicio" />
      <div className="grid gap-5 lg:grid-cols-[3fr_2fr]">
        <Card>
          <p className="text-sm text-muted">Siguiente paso</p>
          <h2 className="mt-1 text-2xl">{step.title}</h2>
          <p className="mt-3 max-w-prose text-muted">{step.text}</p>
          <Link href={step.href} className={`${buttonClass()} mt-6`}>
            {step.action}
          </Link>
        </Card>

        <Card>
          <h2 className="text-lg">Tu progreso</h2>
          <p className="mt-3 mb-3">
            <span className="text-3xl font-semibold">{progress.percent} %</span>{" "}
            <span className="text-sm text-muted">
              {progress.completed_lessons} de {progress.total_lessons} lecciones completadas
            </span>
          </p>
          <ProgressBar done={progress.completed_lessons} total={progress.total_lessons} />
          {progress.review.length > 0 && (
            <div className="mt-5 text-sm">
              <h3 className="font-medium">Para repasar, según tu último test</h3>
              <ul className="mt-2 space-y-1.5">
                {progress.review.map((lesson) => (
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
            </div>
          )}
          {data.recent_attempts.length > 0 && (
            <div className="mt-5">
              <h3 className="text-sm font-medium">Últimos tests</h3>
              <AttemptList attempts={data.recent_attempts} titled />
            </div>
          )}
          <p className="mt-5 text-sm">
            <span className="text-lg font-semibold">
              {data.published_modules} de {data.total_modules}
            </span>{" "}
            módulos publicados
          </p>
        </Card>

        {onboarding.completed && (
          <Card>
            <h2 className="text-lg">Tu punto de partida</h2>
            <dl className="mt-4 space-y-3 text-sm">
              <div>
                <dt className="text-muted">Nivel</dt>
                <dd>
                  {onboarding.experience_level
                    ? LEVEL_LABELS[onboarding.experience_level].label
                    : "Sin indicar"}
                </dd>
              </div>
              <div>
                <dt className="text-muted">Objetivos</dt>
                <dd>
                  {onboarding.goals?.length
                    ? onboarding.goals.map((goal) => GOAL_LABELS[goal]).join(" · ")
                    : "Sin indicar"}
                </dd>
              </div>
              <div>
                <dt className="text-muted">Tiempo disponible</dt>
                <dd>
                  {onboarding.weekly_minutes
                    ? weeklyTimeLabel(onboarding.weekly_minutes)
                    : "Sin indicar"}
                </dd>
              </div>
            </dl>
            <Link
              href="/settings/profile"
              className="mt-4 inline-flex min-h-11 items-center text-sm font-medium underline underline-offset-4"
            >
              Cambiar respuestas
            </Link>
          </Card>
        )}

        <Card>
          <h2 className="text-lg">Qué puedes hacer hoy</h2>
          <p className="mt-3 text-sm">
            Leer las lecciones, hacer los tests, buscar un término en el{" "}
            <Link href="/glossary" className="underline underline-offset-4">
              glosario
            </Link>
            , buscar empresas inventadas en el{" "}
            <Link href="/market" className="underline underline-offset-4">
              mercado histórico
            </Link>
            , preguntar al{" "}
            <Link href="/mentor" className="underline underline-offset-4">
              mentor
            </Link>{" "}
            y comparar herramientas y metodologías en{" "}
            <Link href="/academy/resources" className="underline underline-offset-4">
              Recursos y referentes
            </Link>
            .
          </p>
          <p className="mt-3 text-sm text-muted">
            Todavía no hay precios reales ni backtests. Aparecerán en el menú cuando funcionen de
            verdad.
          </p>
        </Card>
      </div>
    </>
  );
}
