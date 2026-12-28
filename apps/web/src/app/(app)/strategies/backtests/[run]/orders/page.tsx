import type { Metadata } from "next";
import Link from "next/link";
import { redirect } from "next/navigation";
import { Breadcrumbs } from "@/components/academy/breadcrumbs";
import { OrderTable, Pages } from "@/components/backtest/tables";
import { PageHeader, Tag } from "@/components/ui";
import { serverApi, unwrap } from "@/lib/api/server";
import { DEMO, readPage } from "@/lib/backtest";
import { formatNumber } from "@/lib/labels";
import { marketHref, textParam } from "@/lib/market";

export const metadata: Metadata = { title: "Órdenes del backtest" };

const SIZE = 50;

export default async function OrdersPage({
  params,
  searchParams,
}: PageProps<"/strategies/backtests/[run]/orders">) {
  const [{ run: id }, search] = await Promise.all([params, searchParams]);
  const api = await serverApi();
  const path = { run_id: id };
  const home = `/strategies/backtests/${id}`;
  const run = unwrap(await api.GET("/api/v1/backtests/{run_id}", { params: { path } }));
  const { report } = run;
  if (!report) redirect(home); // it says there why
  const page = readPage(textParam(search, "pagina"));
  const show = textParam(search, "ver");
  const orders = unwrap(
    await api.GET("/api/v1/backtests/{run_id}/orders", {
      params: {
        path,
        query: { show: show || undefined, limit: SIZE, offset: (page - 1) * SIZE },
      },
    }),
  );
  const filters = [
    { key: "", label: "Todas", count: report.signals },
    { key: "filled", label: "Hechas", count: report.filled },
    ...report.rejections.map((one) => ({ key: one.reason, label: one.text, count: one.orders })),
  ];
  return (
    <>
      <Breadcrumbs
        items={[
          { href: "/strategies", label: "Estrategias" },
          { href: home, label: `Backtest de «${run.title}»` },
        ]}
      />
      <PageHeader title="Órdenes">
        Cada decisión del motor, también las que no se hicieron y por qué.
      </PageHeader>
      {orders.label && (
        <p className="mb-5">
          <Tag>{DEMO}</Tag>
        </p>
      )}
      <nav aria-label="Filtrar órdenes" className="mb-6">
        <ul className="flex flex-wrap gap-x-5 gap-y-1 text-sm">
          {filters.map((one) => (
            <li key={one.key}>
              <Link
                href={marketHref(`${home}/orders`, { ver: one.key })}
                aria-current={one.key === show ? "page" : undefined}
                className={`inline-flex min-h-11 items-center underline-offset-4 ${one.key === show ? "font-semibold" : "text-muted underline"}`}
              >
                {one.label.charAt(0).toUpperCase() + one.label.slice(1)} ({formatNumber(one.count)})
              </Link>
            </li>
          ))}
        </ul>
      </nav>
      {orders.items.length === 0 ? (
        <p className="text-sm">No hay ninguna.</p>
      ) : (
        <OrderTable run={id} orders={orders.items} />
      )}
      <Pages
        path={(n) => marketHref(`${home}/orders`, { ver: show, pagina: String(n) })}
        page={page}
        size={SIZE}
        total={orders.total}
      />
    </>
  );
}
