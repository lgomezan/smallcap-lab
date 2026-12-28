import type { Metadata } from "next";
import Link from "next/link";
import { buttonClass, Card, PageHeader } from "@/components/ui";
import type { Dashboard } from "@/lib/api/types";
import { serverApi, unwrap } from "@/lib/api/server";
import { GOAL_LABELS, LEVEL_LABELS, weeklyTimeLabel } from "@/lib/labels";

export const metadata: Metadata = { title: "Inicio" };

const NEXT_STEP: Record<
  Dashboard["next_action"],
  { title: string; text: string; href: string; action: string }
> = {
  complete_onboarding: {
    title: "Cuéntanos desde dónde partes",
    text: "Son tres preguntas opcionales y un aviso de riesgos. Podrás cambiar tus respuestas cuando quieras.",
    href: "/onboarding",
    action: "Empezar",
  },
  wait_for_content: {
    title: "Tu plan está listo. Las lecciones, todavía no",
    text: "El primer módulo, «Qué es la bolsa», será lo primero en publicarse. Mientras tanto puedes ver el temario completo.",
    href: "/academy",
    action: "Ver el temario",
  },
};

export default async function DashboardPage() {
  const data = unwrap(await (await serverApi()).GET("/api/v1/me/learning-dashboard"));
  const step = NEXT_STEP[data.next_action];
  const { onboarding } = data;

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
          <p className="mt-3 text-muted">
            {data.progress_percent === null
              ? "Aún no hay lecciones que completar, así que no hay progreso que medir."
              : `${data.progress_percent} % completado`}
          </p>
          <p className="mt-4 border-t border-line pt-4 text-sm">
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
            Gestionar tu cuenta, definir tu plan y consultar el temario.
          </p>
          <p className="mt-3 text-sm text-muted">
            Todavía no están construidos: lecciones, glosario, tests, mentor, datos históricos ni
            backtests. Aparecerán en el menú cuando funcionen de verdad.
          </p>
        </Card>
      </div>
    </>
  );
}
