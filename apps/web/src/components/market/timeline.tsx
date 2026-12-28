import { amount, Known } from "@/components/market/known";
import { Tag } from "@/components/ui";
import type { Timeline as TimelineData } from "@/lib/api/types";
import { describeAction, formatDate, formatNewYork, METRIC_LABELS } from "@/lib/labels";

type Entry = TimelineData["items"][number];

const FILINGS: Record<TimelineData["filings"], string | null> = {
  included: null,
  not_linked:
    "Sin documentos de la SEC: esta fuente no dice qué número tiene la empresa en su registro.",
  not_ingested: "Los documentos de esta empresa en la SEC todavía no se han descargado.",
};

/** In the order in which things could be known, which is not when they happened. */
export function Timeline({ timeline, day }: { timeline: TimelineData; day: string }) {
  const { items, total, filings } = timeline;
  return (
    <>
      <h2 className="text-lg">Eventos conocidos</h2>
      {items.length === 0 ? (
        <p className="mt-3 text-sm text-muted">Ninguno en esa fecha.</p>
      ) : (
        <ol className="mt-3 max-h-112 divide-y divide-line overflow-y-auto" tabIndex={0}>
          {items.map((entry, index) => (
            <li key={index} className="py-3">
              <Item entry={entry} day={day} />
            </li>
          ))}
        </ol>
      )}
      {total > items.length && (
        <p className="mt-3 text-sm text-muted">
          Se muestran los {items.length} más recientes de {total}.
        </p>
      )}
      {FILINGS[filings] && <p className="mt-3 text-sm text-muted">{FILINGS[filings]}</p>}
    </>
  );
}

function Item({ entry, day }: { entry: Entry; day: string }) {
  const { action, facts = [], filing } = entry;
  if (action)
    return (
      <>
        <p className="flex flex-wrap items-center gap-2 font-medium">
          {describeAction(action)}
          {action.effective_on > day && <Tag>Anunciado, aún no en vigor</Tag>}
        </p>
        <p className="mt-1 text-sm text-muted">
          Efectivo el {formatDate(action.effective_on)}. <Known {...action} />
        </p>
      </>
    );
  if (filing)
    return (
      <>
        <p className="font-medium">
          Documento {filing.form}{" "}
          <a
            href={filing.document_url ?? filing.index_url}
            target="_blank"
            rel="noreferrer"
            className="underline underline-offset-4"
          >
            Abrir en la SEC
          </a>
        </p>
        <p className="mt-1 text-sm text-muted">
          Presentado el {formatDate(filing.filed_on)}. Se cuenta como disponible desde el{" "}
          {formatNewYork(entry.available_at)}.
        </p>
      </>
    );
  const [first] = facts;
  if (!first) return null;
  return (
    <>
      <p className="font-medium">
        Cifras a {formatDate(first.period_end)}
        {facts.some((fact) => fact.revision > 1) && " (corregidas)"}
      </p>
      <p className="mt-1 text-sm">
        {facts
          .map((fact) => `${METRIC_LABELS[fact.metric]}: ${amount(fact.value, fact.unit)}`)
          .join(" · ")}
      </p>
      <p className="mt-1 text-sm text-muted">
        <Known {...first} />
      </p>
    </>
  );
}
