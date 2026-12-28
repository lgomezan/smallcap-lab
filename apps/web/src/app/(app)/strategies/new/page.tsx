import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { Breadcrumbs } from "@/components/academy/breadcrumbs";
import { StrategyWizard } from "@/components/strategy/wizard";
import { PageHeader } from "@/components/ui";
import { serverApi, unwrap } from "@/lib/api/server";
import type { StrategyOrigin, StrategyRules } from "@/lib/api/types";
import { textParam } from "@/lib/market";

export const metadata: Metadata = { title: "Nueva estrategia" };

export default async function NewStrategyPage({ searchParams }: PageProps<"/strategies/new">) {
  const params = await searchParams;
  const api = await serverApi();
  const datasets = unwrap(await api.GET("/api/v1/datasets"));
  const templateId = textParam(params, "plantilla");
  const caseId = textParam(params, "caso");
  const copied = textParam(params, "copia");

  let origin: StrategyOrigin = { kind: "blank" };
  let rules: StrategyRules | undefined;
  let hypothesis = "";
  let from = "";
  if (templateId) {
    const templates = unwrap(await api.GET("/api/v1/strategies/templates"));
    const template = templates.find((t) => t.id === templateId);
    if (!template) notFound();
    origin = { kind: "template", template_id: templateId };
    rules = template.rules;
    from = `Parte del ejemplo «${rules.metadata.title}». Revisa cada regla y elige los datos y las fechas.`;
  } else if (caseId) {
    const found = unwrap(
      await api.GET("/api/v1/research/cases/{case_id}", {
        params: { path: { case_id: caseId } },
      }),
    );
    origin = { kind: "case", case_id: caseId };
    hypothesis = found.note?.hypothesis ?? "";
    from = `Parte de tu caso «${found.title}».`;
  } else if (copied) {
    const number = Number(textParam(params, "version"));
    if (!Number.isInteger(number) || number < 1) notFound();
    const version = unwrap(
      await api.GET("/api/v1/strategies/{strategy_id}/versions/{number}", {
        params: { path: { strategy_id: copied, number } },
      }),
    );
    origin = { kind: "copy", copied_from: copied, copied_version: number };
    rules = version.definition;
    from = `Copia de la versión ${number} de «${rules.metadata.title}». La original no cambia.`;
  }

  return (
    <>
      <Breadcrumbs items={[{ href: "/strategies", label: "Estrategias" }]} />
      <PageHeader title="Nueva estrategia">
        {from || "Cada regla la decides tú. Lo que dejes sin definir se te pedirá al final."}
      </PageHeader>
      <StrategyWizard
        key={JSON.stringify(origin)}
        target={{ mode: "create", origin }}
        rules={rules}
        hypothesis={hypothesis}
        datasets={datasets.filter((d) => d.verdict !== "blocked")}
      />
    </>
  );
}
