import type { Metadata } from "next";
import Link from "next/link";
import { MarketTabs } from "@/components/tabs";
import { buttonClass, Notice, PageHeader, Tag } from "@/components/ui";
import { serverApi, unwrap } from "@/lib/api/server";
import { formatDate } from "@/lib/labels";
import { marketDay, textParam } from "@/lib/market";

export const metadata: Metadata = { title: "Casos" };

export default async function CasesPage({ searchParams }: PageProps<"/market/cases">) {
  const params = await searchParams;
  const cases = unwrap(await (await serverApi()).GET("/api/v1/research/cases"));
  return (
    <>
      <PageHeader title="Casos">
        Sigue una empresa sesión a sesión, sin ver lo que viene después, y escribe lo que piensas
        antes de conocer el desenlace. Solo los ves tú.
      </PageHeader>
      <MarketTabs
        place={{ datos: textParam(params, "datos"), fecha: textParam(params, "fecha") }}
      />
      {cases.length === 0 ? (
        <Notice>
          Todavía no tienes ningún caso. Elige una empresa en{" "}
          <Link href="/market" className="underline underline-offset-4">
            Empresas
          </Link>{" "}
          y pulsa «Abrir caso» en su ficha.
        </Notice>
      ) : (
        <>
          <ul className="divide-y divide-line border-y border-line">
            {cases.map((one) => (
              <li key={one.id}>
                <Link href={`/market/cases/${one.id}`} className="group block py-4">
                  <span className="flex flex-wrap items-center gap-x-3 gap-y-1">
                    <span className="font-mono font-medium text-accent">{one.symbol}</span>
                    <span className="min-w-0 break-words underline-offset-4 group-hover:underline">
                      {one.title}
                    </span>
                    {one.dataset.label && <Tag>{one.dataset.label}</Tag>}
                  </span>
                  <span className="mt-1 block text-sm text-muted">
                    Del {formatDate(marketDay(one.started_as_of))} al{" "}
                    {formatDate(marketDay(one.as_of))} ·{" "}
                    {one.revisions === 0
                      ? "sin notas"
                      : one.revisions === 1
                        ? "1 versión de las notas"
                        : `${one.revisions} versiones de las notas`}
                  </span>
                </Link>
              </li>
            ))}
          </ul>
          <a
            href="/api/v1/research/notes.md"
            download
            className={`${buttonClass("secondary")} mt-6`}
          >
            Descargar todas las notas
          </a>
        </>
      )}
    </>
  );
}
