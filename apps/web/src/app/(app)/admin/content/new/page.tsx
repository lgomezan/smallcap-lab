import type { Metadata } from "next";
import { Breadcrumbs } from "@/components/academy/breadcrumbs";
import { CreateForm } from "@/components/editor/create-form";
import { NoAccess } from "@/components/no-access";
import { PageHeader } from "@/components/ui";
import { getVisitor, serverApi, unwrap } from "@/lib/api/server";

export const metadata: Metadata = { title: "Crear contenido" };

export default async function NewContentPage() {
  const visitor = await getVisitor();
  if (visitor.state !== "signed-in" || visitor.user.role !== "admin") return <NoAccess />;
  const { modules } = unwrap(await (await serverApi()).GET("/api/v1/academy/modules"));

  return (
    <>
      <Breadcrumbs items={[{ href: "/admin/content", label: "Contenido" }]} />
      <PageHeader title="Crear contenido">
        Se crea como borrador. Podrás completarlo con calma antes de publicarlo.
      </PageHeader>
      <CreateForm modules={modules} />
    </>
  );
}
