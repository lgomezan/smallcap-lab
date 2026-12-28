"use client";

import { useState } from "react";
import { BARS, relativeVolume } from "@/lib/figures";
import { formatNumber } from "@/lib/labels";
import { useWidth } from "@/lib/use-width";
import { DataTable, Figure, HorizontalGrid, RangeField, Results, scale } from "./parts";

const LEFT = 44;
const PRICE = { top: 10, bottom: 230 };
const VOLUME = { top: 262, bottom: 330 };
const HEIGHT = 356;
const price = (value: number) => formatNumber(value, 2);
const thousands = (value: number) => formatNumber(value / 1000);

export function Candles() {
  const [selected, setSelected] = useState(12);
  const [ref, width] = useWidth<HTMLDivElement>();
  const step = (width - LEFT) / BARS.length;
  const x = (index: number) => LEFT + step * (index + 0.5);
  const y = scale(4.6, 6.2, PRICE.bottom, PRICE.top);
  const v = scale(0, 1_000_000, VOLUME.bottom, VOLUME.top);
  const body = Math.min(18, step * 0.6);
  const bar = BARS[selected]!;
  const relative = relativeVolume(BARS, selected);
  const rising = bar.close >= bar.open;

  function pick(clientX: number, element: SVGSVGElement) {
    const index = Math.floor((clientX - element.getBoundingClientRect().left - LEFT) / step);
    setSelected(Math.min(BARS.length - 1, Math.max(0, index)));
  }

  return (
    <Figure
      title="Quince sesiones de una acción inventada"
      caption="Vela hueca: el cierre está por encima de la apertura. Vela rellena: está por debajo. El volumen relativo compara con la media de las 10 sesiones anteriores."
    >
      <div ref={ref} className="overflow-hidden contain-inline-size">
        <svg
          role="img"
          aria-label="Gráfico de velas y volumen. Los valores están en la tabla de datos."
          width={width}
          height={HEIGHT}
          className="touch-pan-y"
          onPointerMove={(event) => pick(event.clientX, event.currentTarget)}
          onPointerDown={(event) => pick(event.clientX, event.currentTarget)}
        >
          <rect
            x={x(selected) - step / 2}
            y={0}
            width={step}
            height={VOLUME.bottom}
            className="fill-raised"
          />
          <HorizontalGrid
            ticks={[4.8, 5.2, 5.6, 6]}
            y={y}
            width={width}
            left={LEFT}
            format={price}
          />
          <HorizontalGrid
            ticks={[0, 500_000, 1_000_000]}
            y={v}
            width={width}
            left={LEFT}
            format={thousands}
          />
          {BARS.map((b, index) => {
            const top = y(Math.max(b.open, b.close));
            const bottom = y(Math.min(b.open, b.close));
            const up = b.close >= b.open;
            return (
              <g key={index} className="stroke-ink">
                <line x1={x(index)} x2={x(index)} y1={y(b.high)} y2={top} strokeWidth={1.5} />
                <line x1={x(index)} x2={x(index)} y1={bottom} y2={y(b.low)} strokeWidth={1.5} />
                <rect
                  x={x(index) - body / 2}
                  y={top}
                  width={body}
                  height={Math.max(1.5, bottom - top)}
                  strokeWidth={1.5}
                  className={up ? "fill-surface" : "fill-ink"}
                />
                <rect
                  x={x(index) - body / 2}
                  y={v(b.volume)}
                  width={body}
                  height={VOLUME.bottom - v(b.volume)}
                  className={`stroke-none ${index === selected ? "fill-accent" : "fill-line-strong"}`}
                />
              </g>
            );
          })}
          <text x={LEFT} y={VOLUME.top - 12} className="fill-muted text-xs">
            Volumen (miles de acciones)
          </text>
          {[0, 4, 9, 14].map((index) => (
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
        id="candle-session"
        label="Sesión"
        min={1}
        max={BARS.length}
        value={selected + 1}
        display={`${selected + 1} · ${rising ? "alcista" : "bajista"}`}
        onChange={(value) => setSelected(value - 1)}
      />
      <Results
        items={[
          ["Apertura", price(bar.open)],
          ["Máximo", price(bar.high)],
          ["Mínimo", price(bar.low)],
          ["Cierre", price(bar.close)],
          ["Volumen", formatNumber(bar.volume)],
          ["Vol. relativo", relative === null ? "Sin 10 previas" : formatNumber(relative, 1)],
        ]}
      />
      <DataTable
        summary="Ver los datos en una tabla"
        head={["Sesión", "Apertura", "Máximo", "Mínimo", "Cierre", "Volumen"]}
        rows={BARS.map((b, index) => [
          String(index + 1),
          price(b.open),
          price(b.high),
          price(b.low),
          price(b.close),
          formatNumber(b.volume),
        ])}
      />
    </Figure>
  );
}
