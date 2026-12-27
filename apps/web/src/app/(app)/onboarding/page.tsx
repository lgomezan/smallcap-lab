import type { Metadata } from "next";
import { redirect } from "next/navigation";
import { OnboardingForm } from "@/components/onboarding-form";
import { PageHeader } from "@/components/ui";
import { serverApi, unwrap } from "@/lib/api/server";

export const metadata: Metadata = { title: "Tu punto de partida" };

export default async function OnboardingPage() {
  const onboarding = unwrap(await (await serverApi()).GET("/api/v1/me/onboarding"));
  if (onboarding.completed) redirect("/settings/profile");

  return (
    <>
      <PageHeader title="Tu punto de partida">
        Las preguntas son opcionales y solo sirven para orientar tu aprendizaje. El aviso de riesgos
        sí es obligatorio.
      </PageHeader>
      <OnboardingForm initial={onboarding} />
    </>
  );
}
