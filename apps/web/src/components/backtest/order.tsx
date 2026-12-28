import type { ReactNode } from "react";
import type { BacktestOrder } from "@/lib/api/types";
import { formatUsd } from "@/lib/backtest";
import { formatNumber, formatPrice, formatShortDate } from "@/lib/labels";

const OPS: Record<string, string> = { gt: ">", gte: "≥", lt: "<", lte: "≤" };
const shown = (text: string) =>
  Number.isNaN(Number(text)) ? text : formatNumber(Number(text), Number(text) % 1 ? 4 : 0);

function Row({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div className="grid gap-x-6 gap-y-1 py-2.5 sm:grid-cols-[14rem_1fr]">
      <dt className="text-muted">{label}</dt>
      <dd className="min-w-0 break-words">{children}</dd>
    </div>
  );
}

/** From the signal to the fill: when it was decided, why, and at what price it was done. */
export function OrderDetail({ order }: { order: BacktestOrder }) {
  const buys = order.side === "buy";
  return (
    <dl className="divide-y divide-line border-y border-line text-sm">
      <Row label="Decidida">Al cierre del {formatShortDate(order.decided_on)}</Row>
      <Row label="Por qué">
        <ul className="space-y-2">
          {order.why.map((one) => (
            <li key={one.text}>
              {one.text}
              <span className="block font-mono text-muted">
                {shown(one.left)}
                {one.op && one.right !== null && ` ${OPS[one.op]} ${shown(one.right)}`}
              </span>
            </li>
          ))}
        </ul>
      </Row>
      {buys && (
        <Row label="Cantidad">
          {formatNumber(order.quantity)} acciones.{" "}
          {order.limited_by
            ? `Se quedó ahí por: ${order.limited_by}.`
            : "Es el máximo por posición."}
        </Row>
      )}
      {order.events.map((event) => (
        <Row key={event.on + event.text} label={formatShortDate(event.on)}>
          {event.text}
        </Row>
      ))}
      {order.filled_on && order.open && order.price && order.slippage && order.commission ? (
        <>
          <Row label="Hecha">En la apertura del {formatShortDate(order.filled_on)}</Row>
          <Row label="Precio de apertura">
            <span className="font-mono">{formatPrice(Number(order.open))} USD</span>
          </Row>
          <Row label={buys ? "Precio pagado" : "Precio cobrado"}>
            <span className="font-mono">{formatNumber(Number(order.price), 4)} USD</span>, con el
            slippage: {formatUsd(order.slippage)} en total
          </Row>
          <Row label="Comisión">
            <span className="font-mono">{formatUsd(order.commission)}</span>
          </Row>
        </>
      ) : (
        <Row label="No se hizo">{order.reason}</Row>
      )}
    </dl>
  );
}
