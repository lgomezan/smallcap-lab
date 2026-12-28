import type { Metadata } from "next";
import Link from "next/link";
import { OnboardingForm } from "@/components/onboarding-form";
import { SessionList } from "@/components/session-list";
import { buttonClass, Card, PageHeader } from "@/components/ui";
import { serverApi, unwrap } from "@/lib/api/server";

export const metadata: Metadata = { title: "Ajustes" };

export default async function SettingsPage() {
  const api = await serverApi();
  const [onboardingResult, sessionsResult] = await Promise.all([
    api.GET("/api/v1/me/onboarding"),
    api.GET("/api/v1/me/sessions"),
  ]);
  const onboarding = unwrap(onboardingResult);
  const sessions = unwrap(sessionsResult);

  return (
    <>
      <PageHeader title="Ajustes" />
      <div className="space-y-12">
        <section aria-labelledby="plan">
          <h2 id="plan" className="mb-5 text-xl">
            Tu punto de partida
          </h2>
          {onboarding.completed ? (
            <OnboardingForm initial={onboarding} />
          ) : (
            <Card className="max-w-2xl">
              <p className="text-muted">Todavía no has definido tu punto de partida.</p>
              <Link href="/onboarding" className={`${buttonClass()} mt-5`}>
                Empezar
              </Link>
            </Card>
          )}
        </section>
        <section aria-labelledby="sessions" className="max-w-2xl">
          <h2 id="sessions" className="text-xl">
            Sesiones abiertas
          </h2>
          <p className="mt-2 text-sm text-muted">
            Cierra las que no reconozcas o ya no uses. Solo tú ves esta lista.
          </p>
          <SessionList sessions={sessions} />
        </section>
      </div>
    </>
  );
}
