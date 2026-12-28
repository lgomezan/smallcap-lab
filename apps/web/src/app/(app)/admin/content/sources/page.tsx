import type { Metadata } from "next";
import { Breadcrumbs } from "@/components/academy/breadcrumbs";
import { SourceForm } from "@/components/editor/source-form";
import { NoAccess } from "@/components/no-access";
import { PageHeader } from "@/components/ui";
import { serverApi, unwrap } from "@/lib/api/server";

export const metadata: Metadata = { title: "Fuentes" };

export default async function SourcesPage() {
  const result = await (await serverApi()).GET("/api/v1/admin/sources");
  if (result.response.status === 403) return <NoAccess />;
  return (
    <>
      <Breadcrumbs items={[{ href: "/admin/content", label: "Contenido" }]} />
      <PageHeader title="Fuentes">
        Registra solo páginas que hayas abierto y leído. Cada lección o ficha necesita al menos una
        para poder publicarse.
      </PageHeader>
      <SourceForm sources={unwrap(result)} />
    </>
  );
}
