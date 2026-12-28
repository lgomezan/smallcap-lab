import type { Metadata } from "next";
import Link from "next/link";
import { redirect } from "next/navigation";
import { Breadcrumbs } from "@/components/academy/breadcrumbs";
import { OrderDetail } from "@/components/backtest/order";
import { Card, Tag } from "@/components/ui";
import { serverApi, unwrap } from "@/lib/api/server";
import { DEMO, formatRatio, formatUsd } from "@/lib/backtest";
import { formatNumber, formatShortDate } from "@/lib/labels";
import { marketHref } from "@/lib/market";

export const metadata: Metadata = { title: "Operación" };

const cell = "px-3 py-2.5 first:pl-0 last:pr-0";

export default async function TradePage({
  params,
}: PageProps<"/strategies/backtests/[run]/trades/[number]">) {
  const { run: id, number } = await params;
  const api = await serverApi();
  const home = `/strategies/backtests/${id}`;
  const answer = await api.GET("/api/v1/backtests/{run_id}/trades/{number}", {
    params: { path: { run_id: id, number: Number(number) } },
  });
  if (answer.response.status === 409) redirect(home); // it says there why there are no figures
  const { trade, buy, sell, moves, holding, label, total, source_id } = unwrap(answer);
  const near = (n: number) => `${home}/trades/${n}`;
  const link = "inline-flex min-h-11 items-center underline underline-offset-4";
  const company = marketHref(`/market/symbol/${trade.instrument}`, {
    datos: source_id,
    fecha: buy.decided_on,
  });

  return (
    <>
      <Breadcrumbs
        items={[
          { href: "/strategies", label: "Estrategias" },
          { href: home, label: "Backtest" },
        ]}
      />
      <header className="mb-6">
        <h1 className="text-3xl sm:text-4xl">
          Operación {trade.number}: {trade.symbol}
        </h1>
        <p className="mt-3 flex flex-wrap gap-2">
          {label && <Tag>{DEMO}</Tag>}
          <Tag>{trade.closed_by ?? "Abierta al final"}</Tag>
        </p>
        <p className="mt-4 text-lg">
          {trade.result !== null && trade.ratio !== null ? (
            <>
              Resultado neto:{" "}
              <span className="font-mono">
                {formatUsd(trade.result, true)} ({formatRatio(trade.ratio, true)})
              </span>{" "}
              en {formatNumber(trade.sessions ?? 0)} sesiones
            </>
          ) : (
            <>
              Sin resultado: seguía en cartera.{" "}
              {holding && (
                <>
                  Valía <span className="font-mono">{formatUsd(holding.value)}</span> al cierre del{" "}
                  {formatShortDate(holding.priced_on)}.
                </>
              )}
            </>
          )}
        </p>
      </header>
      <div className="space-y-5">
        <Card>
          <h2 className="mb-4 text-xl">Compra</h2>
          <OrderDetail order={buy} />
          <Link href={company} className={`${link} mt-3 text-sm`}>
            Ver la empresa como se conocía ese día
          </Link>
        </Card>
        {sell && (
          <Card>
            <h2 className="mb-4 text-xl">Venta</h2>
            <OrderDetail order={sell} />
          </Card>
        )}
        <Card>
          <h2 className="mb-1 text-xl">Cuentas</h2>
          <p className="mb-4 text-sm text-muted">
            {trade.result === null
              ? "Todo el dinero que entró y salió por esta operación."
              : "Todo el dinero que entró y salió por esta operación. La suma es el resultado."}
          </p>
          <div
            tabIndex={0}
            role="region"
            aria-label="Movimientos de dinero"
            className="overflow-x-auto"
          >
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-line-strong text-left">
                  {["Día", "Movimiento", "Precio", "Acciones después", "Dinero"].map((name, i) => (
                    <th
                      key={name}
                      scope="col"
                      className={`${cell} font-medium ${i > 1 ? "text-right" : ""}`}
                    >
                      {name}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-line">
                {moves.map((move) => (
                  <tr key={move.on + move.kind}>
                    <td className={`${cell} whitespace-nowrap`}>{formatShortDate(move.on)}</td>
                    <th scope="row" className={`${cell} text-left font-normal`}>
                      {move.text}
                    </th>
                    <td className={`${cell} text-right font-mono whitespace-nowrap`}>
                      {formatNumber(Number(move.price), 4)}
                    </td>
                    <td className={`${cell} text-right font-mono`}>{formatNumber(move.shares)}</td>
                    <td className={`${cell} text-right font-mono whitespace-nowrap`}>
                      {formatUsd(move.amount, true)}
                    </td>
                  </tr>
                ))}
              </tbody>
              {trade.result !== null && (
                <tfoot>
                  <tr className="border-t border-line-strong font-medium">
                    <th scope="row" colSpan={4} className={`${cell} text-left font-medium`}>
                      Resultado neto
                    </th>
                    <td className={`${cell} text-right font-mono whitespace-nowrap`}>
                      {formatUsd(trade.result, true)}
                    </td>
                  </tr>
                </tfoot>
              )}
            </table>
          </div>
          <p className="mt-4 text-sm text-muted">
            Costes incluidos: {formatUsd(trade.commissions)} de comisiones y{" "}
            {formatUsd(trade.slippage)} de slippage. Se ven dos decimales, pero la suma usa las
            cifras exactas.
          </p>
        </Card>
        <nav aria-label="Otras operaciones" className="flex gap-6 text-sm">
          {trade.number > 1 && (
            <Link href={near(trade.number - 1)} className={link}>
              Operación anterior
            </Link>
          )}
          {trade.number < total && (
            <Link href={near(trade.number + 1)} className={link}>
              Operación siguiente
            </Link>
          )}
        </nav>
      </div>
    </>
  );
}
