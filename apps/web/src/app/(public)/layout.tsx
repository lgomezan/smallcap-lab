import { redirect } from "next/navigation";
import type { ReactNode } from "react";
import { Brand } from "@/components/brand";
import { ServiceUnavailable } from "@/components/service-unavailable";
import { ThemeToggle } from "@/components/theme-toggle";
import { getVisitor } from "@/lib/api/server";

const JOURNEY = [
  ["Aprender", "Conceptos, gráficos y riesgos, desde cero."],
  ["Investigar", "Casos históricos, sin conocer el desenlace."],
  ["Formular", "Una hipótesis que se pueda desmentir."],
  ["Probar", "Un backtest con costes y supuestos a la vista."],
  ["Interpretar", "Qué demuestra el resultado y qué no."],
];

export default async function PublicLayout({ children }: { children: ReactNode }) {
  const visitor = await getVisitor();
  if (visitor.state === "unavailable") return <ServiceUnavailable />;
  if (visitor.state === "signed-in") redirect("/app");

  return (
    <div className="grid min-h-dvh lg:grid-cols-[minmax(0,5fr)_minmax(0,6fr)]">
      <main className="flex flex-col p-6 sm:p-10">
        <div className="flex items-center justify-between">
          <Brand />
          <ThemeToggle />
        </div>
        <div className="mx-auto flex w-full max-w-sm flex-1 flex-col justify-center py-12">
          {children}
        </div>
      </main>
      <aside className="hidden border-l border-line bg-surface p-14 lg:flex lg:flex-col lg:justify-center">
        <h2 className="max-w-md text-4xl leading-tight">
          Antes de arriesgar dinero, pon a prueba la idea.
        </h2>
        <p className="mt-4 max-w-md text-muted">
          Este es el recorrido que estamos construyendo. Hoy está disponible la base: tu cuenta y tu
          plan de aprendizaje.
        </p>
        <ol className="mt-10 max-w-md">
          {JOURNEY.map(([title, text], index) => (
            <li key={title} className="flex gap-5 border-l border-line-strong pb-6 pl-6 last:pb-0">
              <span className="font-mono text-sm text-accent">{index + 1}</span>
              <span>
                <span className="block font-medium">{title}</span>
                <span className="block text-sm text-muted">{text}</span>
              </span>
            </li>
          ))}
        </ol>
      </aside>
    </div>
  );
}
