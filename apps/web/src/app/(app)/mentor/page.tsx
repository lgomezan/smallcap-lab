import type { Metadata } from "next";
import { Breadcrumbs } from "@/components/academy/breadcrumbs";
import { MentorChat } from "@/components/mentor/mentor-chat";
import { Notice, PageHeader } from "@/components/ui";
import type { Level } from "@/lib/api/types";
import { serverApi, unwrap } from "@/lib/api/server";

export const metadata: Metadata = { title: "Mentor" };

export default async function MentorPage({ searchParams }: PageProps<"/mentor">) {
  const { about: raw } = await searchParams;
  const slug = typeof raw === "string" && raw ? raw : undefined;
  const api = await serverApi();
  const [overviewResult, historyResult, onboardingResult] = await Promise.all([
    api.GET("/api/v1/mentor", { params: { query: { about: slug } } }),
    api.GET("/api/v1/me/mentor-exchanges"),
    api.GET("/api/v1/me/onboarding"),
  ]);
  const overview = unwrap(overviewResult);
  const { about } = overview;
  const experience = unwrap(onboardingResult).experience_level;
  const level: Level =
    experience === "intermediate" || experience === "advanced" ? experience : "beginner";

  return (
    <>
      {about && (
        <Breadcrumbs
          items={[
            about.kind === "term"
              ? { href: `/glossary/${about.slug}`, label: about.title }
              : { href: `/academy/lesson/${about.slug}`, label: about.title },
          ]}
        />
      )}
      <PageHeader title="Mentor">
        {about
          ? `Pregunta sobre «${about.title}». `
          : "Pregunta sobre lo que explican las lecciones y el glosario. "}
        Siempre verás de dónde sale la respuesta.
      </PageHeader>
      <div className="max-w-prose">
        <Notice>
          {overview.ai_enabled ? (
            <p>
              Responde una IA que solo puede usar el contenido de la Academy. Puede equivocarse:
              comprueba las citas. Tu pregunta se envía a un proveedor externo, sin tu nombre ni tu
              correo.
            </p>
          ) : (
            <p>
              <strong>Modo sin IA.</strong> No hay ningún servicio de IA conectado, así que nadie
              redacta una respuesta: buscamos en la Academy y te enseñamos los fragmentos que hablan
              de lo que preguntas.
            </p>
          )}
          <p className="mt-2">
            No conoce precios ni noticias y no recomienda comprar ni vender. Cada pregunta se trata
            por separado. No escribas datos personales ni contraseñas.
          </p>
        </Notice>
        <MentorChat
          key={about?.slug ?? ""}
          overview={overview}
          initial={unwrap(historyResult)}
          defaultLevel={level}
        />
      </div>
    </>
  );
}
