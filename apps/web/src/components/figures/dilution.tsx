"use client";

import { useState } from "react";
import { dilution } from "@/lib/figures";
import { formatNumber, formatPercent } from "@/lib/labels";
import { Figure, RangeField, Results } from "./parts";

const millions = (value: number) => `${formatNumber(value)} M`;

export function Dilution() {
  const [before, setBefore] = useState(20);
  const [issued, setIssued] = useState(10);
  const [owned, setOwned] = useState(10_000);
  const result = dilution(before * 1e6, issued * 1e6, owned);
  const total = before + issued;
  const width = (value: number) => `${(value / total) * 100}%`;
  return (
    <Figure
      title="Tu parte antes y después de emitir acciones"
      caption="Empresa inventada. El cálculo muestra solo el reparto de la propiedad: no dice qué hará el precio ni si el dinero obtenido se usará bien."
    >
      <div className="grid gap-x-8 sm:grid-cols-3">
        <RangeField
          id="shares-before"
          label="Acciones antes"
          min={5}
          max={100}
          step={1}
          value={before}
          display={millions(before)}
          onChange={setBefore}
        />
        <RangeField
          id="shares-issued"
          label="Acciones nuevas"
          min={0}
          max={100}
          step={1}
          value={issued}
          display={millions(issued)}
          onChange={setIssued}
        />
        <RangeField
          id="shares-owned"
          label="Las tuyas"
          min={1000}
          max={50_000}
          step={1000}
          value={owned}
          display={formatNumber(owned)}
          onChange={setOwned}
        />
      </div>
      <Results
        items={[
          ["Tu parte antes", formatPercent(result.stakeBefore, 4)],
          ["Tu parte ahora", formatPercent(result.stakeAfter, 4)],
          ["Se ha reducido", formatPercent(result.lost)],
          ["Acciones en total", millions(total)],
        ]}
      />
      <div className="space-y-3 text-sm">
        {[
          { label: "Antes", fresh: 0 },
          { label: "Después", fresh: issued },
        ].map(({ label, fresh }) => (
          <div key={label}>
            <p className="mb-1 text-muted">{label}</p>
            <div aria-hidden className="flex h-7 gap-0.5">
              <div className="rounded-r bg-line-strong" style={{ width: width(before) }} />
              {fresh > 0 && <div className="rounded-r bg-accent" style={{ width: width(fresh) }} />}
            </div>
          </div>
        ))}
        <ul className="flex flex-wrap gap-x-6 gap-y-1">
          <li className="flex items-center gap-2">
            <span aria-hidden className="size-3 rounded-sm bg-line-strong" />
            Acciones que ya existían
          </li>
          <li className="flex items-center gap-2">
            <span aria-hidden className="size-3 rounded-sm bg-accent" />
            Acciones nuevas
          </li>
        </ul>
      </div>
    </Figure>
  );
}
