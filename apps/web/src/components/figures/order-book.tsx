"use client";

import { useState } from "react";
import { marketBuy, ORDER_BOOK } from "@/lib/figures";
import { formatNumber, formatPercent } from "@/lib/labels";
import { Figure, RangeField, Results } from "./parts";

const LARGEST = Math.max(...[...ORDER_BOOK.asks, ...ORDER_BOOK.bids].map((l) => l.shares));

function Level({ price, shares, taken = 0 }: { price: number; shares: number; taken?: number }) {
  return (
    <li className="grid grid-cols-[3.5rem_minmax(0,1fr)_7.5rem] items-center gap-3 font-mono text-sm">
      <span>{formatNumber(price, 2)}</span>
      <span aria-hidden className="flex h-4">
        <span className="bg-accent" style={{ width: `${(taken / LARGEST) * 100}%` }} />
        <span
          className="rounded-r bg-line-strong"
          style={{ width: `${((shares - taken) / LARGEST) * 100}%` }}
        />
      </span>
      <span className="text-right">
        {taken > 0 ? `${formatNumber(taken)} de ` : ""}
        {formatNumber(shares)}
      </span>
    </li>
  );
}

export function OrderBook() {
  const [shares, setShares] = useState(1000);
  const { fills, cost, average, slippage } = marketBuy(ORDER_BOOK.asks, shares);
  const total = ORDER_BOOK.asks.reduce((sum, level) => sum + level.shares, 0);
  return (
    <Figure
      title="Compra a mercado en un libro de órdenes"
      caption="Libro inventado y quieto. En la realidad las órdenes aparecen y desaparecen en milésimas de segundo, así que el resultado puede ser peor. En dorado, las acciones que se lleva tu orden."
    >
      <RangeField
        id="book-shares"
        label="Acciones que compras"
        min={100}
        max={total}
        step={100}
        value={shares}
        display={formatNumber(shares)}
        onChange={setShares}
      />
      <Results
        items={[
          ["Precio en pantalla", formatNumber(ORDER_BOOK.asks[0]!.price, 2)],
          ["Precio medio", formatNumber(average, 3)],
          ["Total pagado", `${formatNumber(cost)} $`],
          ["Empeora", formatPercent(slippage)],
        ]}
      />
      <div className="space-y-5">
        <div>
          <p className="mb-2 text-sm text-muted">A la venta (ask): precio y acciones</p>
          <ul className="flex flex-col-reverse gap-1.5">
            {fills.map((level) => (
              <Level key={level.price} {...level} />
            ))}
          </ul>
        </div>
        <div>
          <p className="mb-2 text-sm text-muted">Órdenes de compra en espera (bid)</p>
          <ul className="flex flex-col gap-1.5">
            {ORDER_BOOK.bids.map((level) => (
              <Level key={level.price} {...level} />
            ))}
          </ul>
        </div>
      </div>
    </Figure>
  );
}
