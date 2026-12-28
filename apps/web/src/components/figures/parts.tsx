"use client";

import type { ReactNode } from "react";
import { useHydrated } from "@/lib/use-hydrated";
import { Tag } from "../ui";

export function Figure({
  title,
  caption,
  children,
}: {
  title: string;
  caption: ReactNode;
  children: ReactNode;
}) {
  return (
    <figure className="rounded-xl border border-line bg-surface p-4 sm:p-6">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="font-semibold">{title}</p>
        <Tag>SINTÉTICO/DEMO</Tag>
      </div>
      <div className="mt-5 space-y-5">{children}</div>
      <figcaption className="mt-5 border-t border-line pt-4 text-sm text-muted">
        {caption}
      </figcaption>
    </figure>
  );
}

export function RangeField({
  id,
  label,
  value,
  display,
  onChange,
  ...range
}: {
  id: string;
  label: string;
  value: number;
  display: string;
  min: number;
  max: number;
  step?: number;
  onChange: (value: number) => void;
}) {
  const hydrated = useHydrated();
  return (
    <div>
      <div className="flex justify-between gap-4 text-sm">
        <label htmlFor={id} className="font-medium">
          {label}
        </label>
        <span className="font-mono">{display}</span>
      </div>
      <input
        id={id}
        type="range"
        className="h-11 w-full accent-(--accent)"
        value={value}
        aria-valuetext={display}
        disabled={!hydrated}
        onChange={(event) => onChange(event.target.valueAsNumber)}
        {...range}
      />
    </div>
  );
}

/** Label/value pairs that change with the controls; announced politely. */
export function Results({ items }: { items: [label: string, value: string][] }) {
  return (
    <dl aria-live="polite" className="grid grid-cols-2 gap-x-6 gap-y-4 sm:grid-cols-4">
      {items.map(([label, value]) => (
        <div key={label}>
          <dt className="text-sm text-muted">{label}</dt>
          <dd className="mt-0.5 font-mono text-lg">{value}</dd>
        </div>
      ))}
    </dl>
  );
}

export function DataTable({
  summary,
  head,
  rows,
}: {
  summary: string;
  head: string[];
  rows: string[][];
}) {
  return (
    <details className="text-sm">
      <summary className="flex min-h-11 cursor-pointer items-center font-medium underline underline-offset-4">
        {summary}
      </summary>
      <div tabIndex={0} role="region" aria-label={summary} className="overflow-x-auto">
        <table className="w-full text-right font-mono">
          <thead>
            <tr className="border-b border-line-strong">
              {head.map((cell) => (
                <th key={cell} scope="col" className="px-2 py-2 font-medium first:text-left">
                  {cell}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => (
              <tr key={row[0]} className="border-b border-line">
                {row.map((cell, index) => (
                  <td key={head[index]} className="px-2 py-1.5 first:text-left">
                    {cell}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </details>
  );
}

/** Maps a data range to pixels. */
export const scale = (d0: number, d1: number, r0: number, r1: number) => (value: number) =>
  r0 + ((value - d0) / (d1 - d0)) * (r1 - r0);

export function HorizontalGrid({
  ticks,
  y,
  width,
  left,
  format,
}: {
  ticks: number[];
  y: (value: number) => number;
  width: number;
  left: number;
  format: (value: number) => string;
}) {
  return ticks.map((tick) => (
    <g key={tick}>
      <line x1={left} x2={width} y1={y(tick)} y2={y(tick)} className="stroke-line" />
      <text
        x={left - 8}
        y={y(tick)}
        dy="0.35em"
        textAnchor="end"
        className="fill-muted font-mono text-xs"
      >
        {format(tick)}
      </text>
    </g>
  ));
}
