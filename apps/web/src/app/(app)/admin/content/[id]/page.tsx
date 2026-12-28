import type { Metadata } from "next";
import { Breadcrumbs } from "@/components/academy/breadcrumbs";
import { ContentEditor } from "@/components/editor/content-editor";
import { NoAccess } from "@/components/no-access";
import { PageHeader } from "@/components/ui";
import { serverApi, unwrap } from "@/lib/api/server";
import { KIND_LABELS } from "@/lib/labels";

export const metadata: Metadata = { title: "Editar contenido" };

export default async function EditContentPage({ params }: PageProps<"/admin/content/[id]">) {
  const { id } = await params;
  const api = await serverApi();
  const [item, sources, items] = await Promise.all([
    api.GET("/api/v1/admin/content/{item_id}", { params: { path: { item_id: id } } }),
    api.GET("/api/v1/admin/sources"),
    api.GET("/api/v1/admin/content"),
  ]);
  if (item.response.status === 403) return <NoAccess />;
  const detail = unwrap(item);

  return (
    <>
      <Breadcrumbs items={[{ href: "/admin/content", label: "Contenido" }]} />
      <PageHeader title={detail.title || detail.slug}>
        {KIND_LABELS[detail.kind]}
        {detail.module_code && ` del módulo ${detail.module_code}`}. Los cambios se guardan como
        borrador y no afectan a lo publicado hasta que publiques.
      </PageHeader>
      <ContentEditor
        initial={detail}
        sources={unwrap(sources)}
        lessons={unwrap(items).filter((other) => other.kind === "lesson")}
      />
    </>
  );
}
