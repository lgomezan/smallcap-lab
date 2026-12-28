import type { Metadata } from "next";
import { Breadcrumbs } from "@/components/academy/breadcrumbs";
import { StrategyWizard } from "@/components/strategy/wizard";
import { PageHeader } from "@/components/ui";
import { serverApi, unwrap } from "@/lib/api/server";

export const metadata: Metadata = { title: "Nueva versión" };

export default async function EditStrategyPage({ params }: PageProps<"/strategies/[id]/edit">) {
  const { id } = await params;
  const api = await serverApi();
  const [found, datasets] = await Promise.all([
    api.GET("/api/v1/strategies/{strategy_id}", { params: { path: { strategy_id: id } } }),
    api.GET("/api/v1/datasets"),
  ]);
  const { title, version } = unwrap(found);
  return (
    <>
      <Breadcrumbs
        items={[
          { href: "/strategies", label: "Estrategias" },
          { href: `/strategies/${id}`, label: title },
        ]}
      />
      <PageHeader title="Nueva versión">
        Parte de la versión {version.number}, que se conserva tal como está.
      </PageHeader>
      <StrategyWizard
        key={version.number}
        target={{ mode: "version", strategyId: id, base: version.number }}
        rules={version.definition}
        datasets={unwrap(datasets).filter((d) => d.verdict !== "blocked")}
      />
    </>
  );
}
