"use client";

import { useState } from "react";
import { adjustedCloses, REVERSE_SPLIT } from "@/lib/figures";
import { formatNumber } from "@/lib/labels";
import { useHydrated } from "@/lib/use-hydrated";
import { useWidth } from "@/lib/use-width";
import { DataTable, Figure, HorizontalGrid, RangeField, Results, scale } from "./parts";

const LEFT = 44;
const TOP = 28;
const BOTTOM = 240;
const HEIGHT = 268;
const { at, closes: ORIGINAL } = REVERSE_SPLIT;
const ADJUSTED = adjustedCloses(REVERSE_SPLIT);
const price = (value: number) => formatNumber(value, 2);

export function Split() {
  const hydrated = useHydrated();
  const [view, setView] = useState<"original" | "adjusted">("original");
  const [selected, setSelected] = useState(at);
  const [ref, width] = useWidth<HTMLDivElement>();
  const closes = view === "original" ? ORIGINAL : ADJUSTED;
  const x = scale(0, closes.length - 1, LEFT + 8, width - 8);
  const y = scale(0, 8, BOTTOM, TOP);
  const change = selected ? closes[selected]! / closes[selected - 1]! - 1 : null;

  function pick(clientX: number, element: SVGSVGElement) {
    const position = clientX - element.getBoundingClientRect().left;
    const index = Math.round((position - x(0)) / (x(1) - x(0)));
    setSelected(Math.min(closes.length - 1, Math.max(0, index)));
  }

  return (
    <Figure
      title="Un reverse split de 1 por 10, con y sin ajuste"
      caption="Empresa inventada. El cambio de número de acciones se aplica en la sesión 11. Las dos vistas describen a la misma empresa y la misma inversión."
    >
      <fieldset className="flex flex-wrap gap-2" disabled={!hydrated}>
        <legend className="mb-2 text-sm font-medium">Precio que se dibuja</legend>
        {(["original", "adjusted"] as const).map((value) => (
          <label
            key={value}
            className="flex min-h-11 cursor-pointer items-center gap-2 rounded-lg border border-line px-4 text-sm hover:bg-raised has-checked:border-accent has-checked:bg-accent-soft"
          >
            <input
              type="radio"
              name="split-view"
              className="accent-(--accent)"
              checked={view === value}
              onChange={() => setView(value)}
            />
            {value === "original" ? "Original" : "Ajustado"}
          </label>
        ))}
      </fieldset>
      <div ref={ref} className="overflow-hidden contain-inline-size">
        <svg
          role="img"
          aria-label="Gráfico de cierres. Los valores están en la tabla de datos."
          width={width}
          height={HEIGHT}
          className="touch-pan-y"
          onPointerMove={(event) => pick(event.clientX, event.currentTarget)}
          onPointerDown={(event) => pick(event.clientX, event.currentTarget)}
        >
          <HorizontalGrid ticks={[0, 2, 4, 6, 8]} y={y} width={width} left={LEFT} format={price} />
          <line
            x1={x(at - 0.5)}
            x2={x(at - 0.5)}
            y1={TOP - 8}
            y2={BOTTOM}
            strokeDasharray="4 4"
            className="stroke-line-strong"
          />
          <text x={x(at - 0.5)} y={12} textAnchor="middle" className="fill-muted text-xs">
            Reverse split
          </text>
          <polyline
            points={closes.map((close, index) => `${x(index)},${y(close)}`).join(" ")}
            className="fill-none stroke-ink"
            strokeWidth={2}
            strokeLinejoin="round"
          />
          <circle
            cx={x(selected)}
            cy={y(closes[selected]!)}
            r={5}
            strokeWidth={2}
            className="fill-accent stroke-surface"
          />
          {[0, 4, 9, 14, 19].map((index) => (
            <text
              key={index}
              x={x(index)}
              y={HEIGHT - 6}
              textAnchor="middle"
              className="fill-muted font-mono text-xs"
            >
              {index + 1}
            </text>
          ))}
        </svg>
      </div>
      <RangeField
        id="split-session"
        label="Sesión"
        min={1}
        max={closes.length}
        value={selected + 1}
        display={String(selected + 1)}
        onChange={(value) => setSelected(value - 1)}
      />
      <Results
        items={[
          ["Cierre dibujado", price(closes[selected]!)],
          [
            "Cambio diario",
            change === null
              ? "—"
              : `${change >= 0 ? "+" : "−"}${formatNumber(Math.abs(change) * 100, 1)} %`,
          ],
          ["Original", price(ORIGINAL[selected]!)],
          ["Ajustado", price(ADJUSTED[selected]!)],
        ]}
      />
      <DataTable
        summary="Ver los datos en una tabla"
        head={["Sesión", "Original", "Ajustado"]}
        rows={ORIGINAL.map((close, index) => [
          String(index + 1),
          price(close),
          price(ADJUSTED[index]!),
        ])}
      />
    </Figure>
  );
}
