import type { Metadata } from "next";
import Link from "next/link";
import { NoAccess } from "@/components/no-access";
import { AdminTabs } from "@/components/tabs";
import { buttonClass, PageHeader, Tag } from "@/components/ui";
import type { ItemSummary } from "@/lib/api/types";
import { serverApi, unwrap } from "@/lib/api/server";
import { KIND_LABELS } from "@/lib/labels";

export const metadata: Metadata = { title: "Contenido" };

const GROUPS = Object.keys(KIND_LABELS) as ItemSummary["kind"][];

export default async function ContentPage() {
  const result = await (await serverApi()).GET("/api/v1/admin/content");
  if (result.response.status === 403) return <NoAccess />;
  const items = unwrap(result);

  return (
    <>
      <AdminTabs />
      <PageHeader title="Contenido">
        Lecciones, tests, términos del glosario y fichas de Academy. Lo que está en borrador solo lo
        ve la administración.
      </PageHeader>
      <div className="flex flex-wrap gap-3">
        <Link href="/admin/content/new" className={buttonClass()}>
          Crear contenido
        </Link>
        <Link href="/admin/content/sources" className={buttonClass("secondary")}>
          Gestionar fuentes
        </Link>
      </div>
      {items.length === 0 && <p className="mt-8 text-muted">Todavía no hay contenido.</p>}
      <div className="mt-10 space-y-10">
        {GROUPS.filter((kind) => items.some((item) => item.kind === kind)).map((kind) => (
          <section key={kind}>
            <h2 className="text-lg">{KIND_LABELS[kind]}</h2>
            <ul className="mt-3 divide-y divide-line border-y border-line">
              {items
                .filter((item) => item.kind === kind)
                .map((item) => (
                  <li key={item.id} className="flex flex-wrap items-center gap-x-4 gap-y-2 py-3">
                    {item.module_code && (
                      <span className="font-mono text-sm text-accent">{item.module_code}</span>
                    )}
                    <Link
                      href={`/admin/content/${item.id}`}
                      className="min-w-0 flex-1 basis-60 font-medium underline underline-offset-4"
                    >
                      {item.title || item.slug}
                    </Link>
                    {item.published_version !== null && (
                      <Tag>{`Publicada v${item.published_version}`}</Tag>
                    )}
                    {item.draft_version !== null && <Tag>{`Borrador v${item.draft_version}`}</Tag>}
                    {item.published_version === null && item.draft_version === null && (
                      <Tag>Retirada</Tag>
                    )}
                  </li>
                ))}
            </ul>
          </section>
        ))}
      </div>
    </>
  );
}
