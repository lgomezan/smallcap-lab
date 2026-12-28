import Link from "next/link";
import type { ReactNode } from "react";
import { Tag } from "@/components/ui";
import type { BacktestOrder, BacktestTrade } from "@/lib/api/types";
import { formatRatio, formatUsd } from "@/lib/backtest";
import { formatNumber, formatShortDate } from "@/lib/labels";

const cell = "px-3 py-3 first:pl-0 last:pr-0";

function Table({ label, head, children }: { label: string; head: string[]; children: ReactNode }) {
  return (
    <div tabIndex={0} role="region" aria-label={label} className="overflow-x-auto">
      <table className="w-full text-sm">
        <thead>
          <tr className="border-b border-line-strong text-left">
            {head.map((name, index) => (
              <th
                key={name}
                scope="col"
                className={`${cell} font-medium whitespace-nowrap ${index > 2 ? "text-right" : ""}`}
              >
                {name}
              </th>
            ))}
          </tr>
        </thead>
        <tbody className="divide-y divide-line">{children}</tbody>
      </table>
    </div>
  );
}

const figure = `${cell} text-right font-mono whitespace-nowrap`;

export function TradeTable({ run, trades }: { run: string; trades: BacktestTrade[] }) {
  return (
    <Table
      label="Operaciones"
      head={["Operación", "Compra", "Venta", "Acciones", "Pagado", "Costes", "Resultado"]}
    >
      {trades.map((trade) => (
        <tr key={trade.number}>
          <th scope="row" className={`${cell} text-left font-normal whitespace-nowrap`}>
            <Link
              href={`/strategies/backtests/${run}/trades/${trade.number}`}
              className="underline underline-offset-4"
            >
              {trade.number}. <span className="font-mono font-medium">{trade.symbol}</span>
            </Link>
          </th>
          <td className={`${cell} whitespace-nowrap`}>{formatShortDate(trade.opened_on)}</td>
          <td className={`${cell} whitespace-nowrap`}>
            {trade.closed_on ? formatShortDate(trade.closed_on) : <Tag>Abierta</Tag>}
          </td>
          <td className={figure}>{formatNumber(trade.bought)}</td>
          <td className={figure}>{formatUsd(trade.paid)}</td>
          <td className={figure}>
            {formatUsd(Number(trade.commissions) + Number(trade.slippage))}
          </td>
          <td className={figure}>
            {trade.result === null || trade.ratio === null
              ? "Sin cerrar"
              : `${formatUsd(trade.result, true)} (${formatRatio(trade.ratio, true)})`}
          </td>
        </tr>
      ))}
    </Table>
  );
}

export function OrderTable({ run, orders }: { run: string; orders: BacktestOrder[] }) {
  return (
    <Table label="Órdenes" head={["Decidida", "Orden", "Qué pasó", "Acciones", "Precio"]}>
      {orders.map((order) => (
        <tr key={order.number} className="align-top">
          <td className={`${cell} whitespace-nowrap`}>{formatShortDate(order.decided_on)}</td>
          <th scope="row" className={`${cell} text-left font-normal whitespace-nowrap`}>
            {order.side === "buy" ? "Comprar" : "Vender"}{" "}
            <span className="font-mono font-medium">{order.symbol}</span>
          </th>
          <td className={`${cell} min-w-56`}>
            {order.status === "filled" && order.filled_on ? (
              <Link
                href={`/strategies/backtests/${run}/trades/${order.trade}`}
                className="underline underline-offset-4"
              >
                Hecha el {formatShortDate(order.filled_on)}, operación {order.trade}
              </Link>
            ) : (
              <>No se hizo: {order.reason}</>
            )}
            {order.events.map((event) => (
              <span key={event.on + event.text} className="mt-1 block text-muted">
                {formatShortDate(event.on)}: {event.text}
              </span>
            ))}
          </td>
          <td className={figure}>{formatNumber(order.filled || order.quantity)}</td>
          <td className={figure}>{order.price ? formatUsd(order.price) : "Sin precio"}</td>
        </tr>
      ))}
    </Table>
  );
}

export function Pages({
  path,
  page,
  size,
  total,
}: {
  path: (page: number) => string;
  page: number;
  size: number;
  total: number;
}) {
  const last = Math.ceil(total / size);
  if (last <= 1) return null;
  const link = "inline-flex min-h-11 items-center underline underline-offset-4";
  return (
    <nav aria-label="Páginas" className="mt-4 flex flex-wrap items-center gap-6 text-sm">
      {page > 1 && (
        <Link href={path(page - 1)} className={link}>
          Anterior
        </Link>
      )}
      <span className="text-muted">
        Página {page} de {last}
      </span>
      {page < last && (
        <Link href={path(page + 1)} className={link}>
          Siguiente
        </Link>
      )}
    </nav>
  );
}
