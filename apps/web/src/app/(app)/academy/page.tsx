import type { Metadata } from "next";
import Link from "next/link";
import { AcademyTabs } from "@/components/academy/tabs";
import { Notice, PageHeader, Tag } from "@/components/ui";
import type { AcademyModule, ModuleProgress } from "@/lib/api/types";
import { serverApi, unwrap } from "@/lib/api/server";

export const metadata: Metadata = { title: "Academy" };

const STAGES: { release: AcademyModule["planned_release"]; title: string; status: string }[] = [
  { release: "E1", title: "Fundamentos", status: "Próximamente" },
  { release: "E2", title: "Investigar el mercado", status: "Más adelante" },
  { release: "E3", title: "Probar estrategias", status: "Más adelante" },
];

function moduleStatus(module: ModuleProgress): string {
  if (module.completed) return "Completado";
  const lessons = `${module.completed_lessons} de ${module.total_lessons} lecciones`;
  if (module.completed_lessons < module.total_lessons) return lessons;
  return `${lessons} · Falta el test`;
}

export default async function AcademyPage() {
  const api = await serverApi();
  const [modules, mine] = await Promise.all([
    api.GET("/api/v1/academy/modules"),
    api.GET("/api/v1/me/progress"),
  ]);
  const academy = unwrap(modules);
  const progress = new Map(unwrap(mine).modules.map((module) => [module.code, module]));

  return (
    <>
      <PageHeader title="Academy">
        Doce módulos para pasar de no saber qué es una acción a evaluar una estrategia con espíritu
        crítico. Puedes abrirlos en el orden que quieras, aunque están pensados para leerse
        seguidos.
      </PageHeader>
      <AcademyTabs />
      {academy.published_modules === 0 && (
        <Notice>
          Todavía no hay ninguna lección publicada. Este es el temario previsto; los módulos se
          podrán abrir cuando su contenido esté escrito y revisado.
        </Notice>
      )}
      <div className="mt-10 space-y-12">
        {STAGES.map(({ release, title, status }) => (
          <section key={release} aria-labelledby={`stage-${release}`}>
            <h2 id={`stage-${release}`} className="text-xl">
              {title}
            </h2>
            <ol className="mt-4 border-l border-line-strong">
              {academy.modules
                .filter((module) => module.planned_release === release)
                .map((module) => (
                  <li
                    key={module.code}
                    className="flex flex-wrap items-baseline gap-x-5 gap-y-1 border-b border-line py-4 pl-5 last:border-b-0"
                  >
                    <span className="font-mono text-sm text-accent">{module.code}</span>
                    <span className="min-w-0 flex-1 basis-56">
                      {module.published ? (
                        <Link
                          href={`/academy/course/${module.code}`}
                          className="block font-medium underline underline-offset-4"
                        >
                          {module.title}
                        </Link>
                      ) : (
                        <span className="block font-medium">{module.title}</span>
                      )}
                      <span className="block text-sm text-muted">{module.summary}</span>
                    </span>
                    <Tag>
                      {progress.has(module.code)
                        ? moduleStatus(progress.get(module.code)!)
                        : status}
                    </Tag>
                  </li>
                ))}
            </ol>
          </section>
        ))}
      </div>
    </>
  );
}
