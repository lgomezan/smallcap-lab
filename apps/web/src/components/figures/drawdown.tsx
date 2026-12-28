"use client";

import { useState } from "react";
import { gainToRecover } from "@/lib/figures";
import { formatNumber } from "@/lib/labels";
import { useWidth } from "@/lib/use-width";
import { Figure, HorizontalGrid, RangeField, Results, scale } from "./parts";

const LEFT = 52;
const TOP = 10;
const BOTTOM = 220;
const HEIGHT = 262;
const LOSSES = Array.from({ length: 91 }, (_, percent) => percent);
const START = 10_000;
const percent = (value: number) => `${formatNumber(value, value % 1 ? 1 : 0)} %`;

export function Drawdown() {
  const [loss, setLoss] = useState(50);
  const [ref, width] = useWidth<HTMLDivElement>();
  const x = scale(0, 90, LEFT, width - 12);
  const y = scale(0, 900, BOTTOM, TOP);
  const gain = Math.round(gainToRecover(loss / 100) * 1000) / 10;

  return (
    <Figure
      title="Lo que hay que ganar para recuperar una pérdida"
      caption="Es aritmética, no una previsión: la curva vale para cualquier inversión. No tiene en cuenta costes ni el tiempo que se tarda en recuperarse, si es que ocurre."
    >
      <RangeField
        id="loss"
        label="Pérdida"
        min={1}
        max={90}
        value={loss}
        display={percent(loss)}
        onChange={setLoss}
      />
      <Results
        items={[
          ["Empiezas con", `${formatNumber(START)} $`],
          ["Te quedan", `${formatNumber(START * (1 - loss / 100))} $`],
          ["Debes ganar", percent(gain)],
        ]}
      />
      <div ref={ref} className="overflow-hidden contain-inline-size">
        <svg
          role="img"
          aria-label={`Curva creciente: con una pérdida del ${percent(loss)} hace falta ganar un ${percent(gain)}.`}
          width={width}
          height={HEIGHT}
        >
          <HorizontalGrid
            ticks={[0, 300, 600, 900]}
            y={y}
            width={width}
            left={LEFT}
            format={percent}
          />
          <polyline
            points={LOSSES.map((l) => `${x(l)},${y(gainToRecover(l / 100) * 100)}`).join(" ")}
            className="fill-none stroke-ink"
            strokeWidth={2}
          />
          <line
            x1={x(loss)}
            x2={x(loss)}
            y1={y(gain)}
            y2={BOTTOM}
            strokeDasharray="4 4"
            className="stroke-accent"
          />
          <circle
            cx={x(loss)}
            cy={y(gain)}
            r={6}
            strokeWidth={2}
            className="fill-accent stroke-surface"
          />
          {[0, 25, 50, 75, 90].map((tick) => (
            <text
              key={tick}
              x={x(tick)}
              y={BOTTOM + 18}
              textAnchor="middle"
              className="fill-muted font-mono text-xs"
            >
              {tick}
            </text>
          ))}
          <text x={width - 12} y={HEIGHT - 4} textAnchor="end" className="fill-muted text-xs">
            Pérdida (%)
          </text>
        </svg>
      </div>
    </Figure>
  );
}
