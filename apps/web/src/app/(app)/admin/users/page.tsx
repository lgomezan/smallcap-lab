import type { Metadata } from "next";
import Link from "next/link";
import { PageHeader, Tag } from "@/components/ui";
import { serverApi, unwrap } from "@/lib/api/server";
import { formatDate, ROLE_LABELS } from "@/lib/labels";

export const metadata: Metadata = { title: "Cuentas" };

const PAGE_SIZE = 50;

export default async function AdminUsersPage({ searchParams }: PageProps<"/admin/users">) {
  const requested = Number((await searchParams).pagina);
  const page = Number.isInteger(requested) && requested >= 1 && requested <= 10_000 ? requested : 1;
  const result = await (
    await serverApi()
  ).GET("/api/v1/admin/users", {
    params: { query: { limit: PAGE_SIZE, offset: (page - 1) * PAGE_SIZE } },
  });
  if (result.response.status === 403) {
    return (
      <PageHeader title="No tienes acceso a esta página">
        Solo la administración puede consultar las cuentas.
      </PageHeader>
    );
  }
  const { items, total } = unwrap(result);
  const link = "inline-flex min-h-11 items-center font-medium underline underline-offset-4";

  return (
    <>
      <PageHeader title="Cuentas">
        {total === 1 ? "1 cuenta" : `${total} cuentas`}. Aquí no se muestran las respuestas ni la
        actividad de nadie. Las altas se hacen desde la consola del servidor.
      </PageHeader>
      {items.length === 0 ? (
        <p className="text-muted">No hay cuentas en esta página.</p>
      ) : (
        <ul className="divide-y divide-line border-y border-line">
          {items.map((user) => (
            <li key={user.id} className="flex flex-wrap items-center gap-x-4 gap-y-2 py-4">
              <span className="min-w-0 flex-1 basis-60">
                <span className="block truncate font-medium">{user.email}</span>
                <span className="text-sm text-muted">Alta: {formatDate(user.created_at)}</span>
              </span>
              <Tag>{ROLE_LABELS[user.role]}</Tag>
              <Tag>{user.status === "active" ? "Activa" : "Desactivada"}</Tag>
            </li>
          ))}
        </ul>
      )}
      <nav aria-label="Páginas" className="mt-6 flex gap-6">
        {page > 1 && (
          <Link className={link} href={`/admin/users?pagina=${page - 1}`}>
            Anteriores
          </Link>
        )}
        {page * PAGE_SIZE < total && (
          <Link className={link} href={`/admin/users?pagina=${page + 1}`}>
            Siguientes
          </Link>
        )}
      </nav>
    </>
  );
}
