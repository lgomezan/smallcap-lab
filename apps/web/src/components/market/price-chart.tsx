"use client";

import { useMemo, useState } from "react";
import { DataTable, HorizontalGrid, RangeField, Results, scale } from "@/components/figures/parts";
import { Tag } from "@/components/ui";
import type { Bars } from "@/lib/api/types";
import {
  ABSENCE_LABELS,
  formatNumber,
  formatPercent,
  formatPrice,
  formatShortDate,
} from "@/lib/labels";
import { dayChange, layout, ticks, type Candle } from "@/lib/market";
import { useWidth } from "@/lib/use-width";

const PRICE = { top: 28, bottom: 280 };
const VOLUME = { top: 316, bottom: 380 };
const HEIGHT = 408;
const CHARACTER = 7.3; // width of a digit in the axis font
const CANDLES_FROM = 4; // px per session; narrower than this, a candle is a smudge

const month = new Intl.DateTimeFormat("es-ES", {
  month: "short",
  year: "2-digit",
  timeZone: "UTC",
});
const compact = new Intl.NumberFormat("es-ES", { notation: "compact", maximumFractionDigits: 1 });

export type Mark = { day: string; label: string };

/** Scales, axis and marks come only from the bars received, which end at the chosen date. */
export function PriceChart({
  title,
  label,
  data,
  marks,
}: {
  title: string;
  label: string | null;
  data: Pick<Bars, "bars" | "absences" | "price_basis">;
  marks: Mark[];
}) {
  const { slots, total } = useMemo(() => layout(data.bars, data.absences), [data]);
  const candles = useMemo(
    () =>
      slots.flatMap((slot, index) =>
        "candle" in slot ? [{ ...slot.candle, start: slot.start, index }] : [],
      ),
    [slots],
  );
  const [selected, setSelected] = useState(candles.length - 1);
  const [ref, width] = useWidth<HTMLDivElement>();
  const bar = candles[selected]!;
  const raw = data.price_basis === "raw";

  const low = Math.min(...candles.map((c) => c.low));
  const high = Math.max(...candles.map((c) => c.high));
  const margin = (high - low || high) * 0.05;
  const priceTicks = ticks(Math.max(0, low - margin), high + margin);
  const volumeTicks = [0, Math.max(1, ...candles.map((c) => c.volume))];
  const left =
    12 +
    CHARACTER *
      Math.max(
        ...priceTicks.map((t) => formatPrice(t).length),
        ...volumeTicks.map((t) => compact.format(t).length),
      );
  const step = (width - left) / total;
  const x = (start: number) => left + step * (start + 0.5);
  const y = scale(Math.max(0, low - margin), high + margin, PRICE.bottom, PRICE.top);
  const v = scale(0, volumeTicks[1]!, VOLUME.bottom, VOLUME.top);
  const body = Math.min(14, Math.max(1, step * 0.65));
  const asLine = step < CANDLES_FROM;
  const change = dayChange(slots, bar.index, raw ? marks.map((m) => m.day) : []);

  function pick(clientX: number, element: SVGSVGElement) {
    const at = (clientX - element.getBoundingClientRect().left - left) / step - 0.5;
    let best = 0;
    candles.forEach((c, i) => {
      if (Math.abs(c.start - at) < Math.abs(candles[best]!.start - at)) best = i;
    });
    setSelected(best);
  }

  return (
    <figure className="rounded-xl border border-line bg-surface p-4 sm:p-6">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="font-semibold">{title}</p>
        {label && <Tag>{label}</Tag>}
      </div>
      <div ref={ref} className="mt-4 overflow-hidden contain-inline-size">
        <svg
          role="img"
          aria-label={`Precio y volumen de ${candles.length} sesiones. Los valores están en la tabla de datos.`}
          width={width}
          height={HEIGHT}
          className="touch-pan-y"
          onPointerMove={(event) => pick(event.clientX, event.currentTarget)}
          onPointerDown={(event) => pick(event.clientX, event.currentTarget)}
        >
          {slots.map(
            (slot) =>
              "gap" in slot && (
                <g key={slot.gap.first_session} data-gap={slot.gap.reason}>
                  <rect
                    x={left + step * slot.start}
                    y={PRICE.top}
                    width={step * slot.size}
                    height={VOLUME.bottom - PRICE.top}
                    className="fill-raised"
                  />
                  {step * slot.size > 80 && (
                    <text
                      x={left + step * (slot.start + slot.size / 2)}
                      y={(PRICE.top + PRICE.bottom) / 2}
                      textAnchor="middle"
                      className="fill-muted text-xs"
                    >
                      Sin precios
                    </text>
                  )}
                </g>
              ),
          )}
          <HorizontalGrid ticks={priceTicks} y={y} width={width} left={left} format={formatPrice} />
          <HorizontalGrid
            ticks={volumeTicks}
            y={v}
            width={width}
            left={left}
            format={(value) => compact.format(value)}
          />
          <line
            x1={x(bar.start)}
            x2={x(bar.start)}
            y1={PRICE.top}
            y2={VOLUME.bottom}
            className="stroke-line-strong"
          />
          {marks.map((mark) => {
            const first = candles.find((c) => c.day >= mark.day);
            if (!first) return null;
            const at = left + step * first.start;
            const flip = at > width * 0.6;
            return (
              <g key={mark.day + mark.label}>
                <line
                  x1={at}
                  x2={at}
                  y1={PRICE.top - 8}
                  y2={VOLUME.bottom}
                  strokeDasharray="4 4"
                  className="stroke-accent"
                />
                <text
                  x={flip ? at - 6 : at + 6}
                  y={PRICE.top - 12}
                  textAnchor={flip ? "end" : "start"}
                  className="fill-accent text-xs"
                >
                  {mark.label}
                </text>
              </g>
            );
          })}
          {asLine ? (
            <ClosingLine candles={candles} x={x} y={y} />
          ) : (
            candles.map((c) => {
              const up = c.close >= c.open;
              const top = y(Math.max(c.open, c.close));
              const bottom = y(Math.min(c.open, c.close));
              return (
                <g key={c.day} strokeWidth={1.25} className={up ? "stroke-up" : "stroke-down"}>
                  <line x1={x(c.start)} x2={x(c.start)} y1={y(c.high)} y2={top} />
                  <line x1={x(c.start)} x2={x(c.start)} y1={bottom} y2={y(c.low)} />
                  <rect
                    x={x(c.start) - body / 2}
                    y={top}
                    width={body}
                    height={Math.max(1, bottom - top)}
                    className={up ? "fill-surface" : "fill-down"}
                  />
                </g>
              );
            })
          )}
          {candles.map((c, index) => (
            <rect
              key={c.day}
              x={x(c.start) - body / 2}
              y={v(c.volume)}
              width={body}
              height={VOLUME.bottom - v(c.volume)}
              className={index === selected ? "fill-accent" : "fill-line-strong"}
            />
          ))}
          <text x={left} y={VOLUME.top - 12} className="fill-muted text-xs">
            Volumen (acciones)
          </text>
          {monthLabels(candles, step).map((c) => (
            <text
              key={c.day}
              x={Math.min(x(c.start), width - 22)}
              y={HEIGHT - 6}
              textAnchor="middle"
              className="fill-muted text-xs"
            >
              {month.format(new Date(c.day))}
            </text>
          ))}
        </svg>
      </div>
      <div className="mt-4 space-y-5">
        <RangeField
          id="session"
          label="Sesión"
          min={1}
          max={candles.length}
          value={selected + 1}
          display={formatShortDate(bar.day)}
          onChange={(value) => setSelected(value - 1)}
        />
        <Results
          items={[
            ["Apertura", formatPrice(bar.open)],
            ["Máximo", formatPrice(bar.high)],
            ["Mínimo", formatPrice(bar.low)],
            ["Cierre", formatPrice(bar.close)],
            ["Cambio al cierre", change === null ? "No comparable" : signed(change)],
            ["Volumen", formatNumber(bar.volume)],
            ["Cierre × volumen", `${compact.format(bar.close * bar.volume)} USD`],
          ]}
        />
        <DataTable
          summary="Ver los datos en una tabla"
          head={["Sesión", "Apertura", "Máximo", "Mínimo", "Cierre", "Volumen"]}
          rows={candles
            .toReversed()
            .map((c) => [
              formatShortDate(c.day),
              formatPrice(c.open),
              formatPrice(c.high),
              formatPrice(c.low),
              formatPrice(c.close),
              formatNumber(c.volume),
            ])}
        />
      </div>
      <figcaption className="mt-5 space-y-2 border-t border-line pt-4 text-sm text-muted">
        <p>
          {asLine
            ? "Con tantas sesiones se dibuja la línea de cierres. Elige un periodo más corto para ver velas."
            : "Vela hueca: el cierre está por encima de la apertura. Vela rellena: está por debajo."}{" "}
          Precios en USD.
        </p>
        <Gaps data={data} />
      </figcaption>
    </figure>
  );
}

const signed = (ratio: number) => `${ratio > 0 ? "+" : ""}${formatPercent(ratio)}`;

type Placed = Candle & { start: number };

/** Broken where a session is missing: joining both ends would invent a price. */
function ClosingLine({
  candles,
  x,
  y,
}: {
  candles: Placed[];
  x: (start: number) => number;
  y: (price: number) => number;
}) {
  const path = candles
    .map(
      (c, i) =>
        `${i && candles[i - 1]!.start === c.start - 1 ? "L" : "M"}${x(c.start)} ${y(c.close)}`,
    )
    .join("");
  return <path d={path} strokeWidth={1.75} className="fill-none stroke-ink" />;
}

/** The first session of each month, leaving out those that would overlap. */
function monthLabels(candles: Placed[], step: number): Placed[] {
  const found: Placed[] = [];
  candles.forEach((c, i) => {
    const before = candles[i - 1];
    if (before?.day.slice(0, 7) === c.day.slice(0, 7)) return;
    const last = found.at(-1);
    if (last && (c.start - last.start) * step < 56) return;
    if (!before && step * 10 < 28 && candles.length > 10) return; // half a month cut by the axis
    found.push(c);
  });
  return found;
}

function Gaps({ data }: { data: Pick<Bars, "absences"> }) {
  const gaps = data.absences.filter((g) => g.reason !== "not_listed" && g.reason !== "delisted");
  if (gaps.length === 0) return null;
  return (
    <div>
      <p>Sesiones sin precio. No se rellenan:</p>
      <ul className="mt-1 list-disc pl-5">
        {gaps.map((gap) => (
          <li key={gap.first_session}>
            {formatShortDate(gap.first_session)}
            {gap.sessions > 1 && ` a ${formatShortDate(gap.last_session)} (${gap.sessions})`}:{" "}
            {ABSENCE_LABELS[gap.reason]}
          </li>
        ))}
      </ul>
    </div>
  );
}
