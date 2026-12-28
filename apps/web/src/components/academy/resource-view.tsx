import type { PersonContent, PlatformContent, Source } from "@/lib/api/types";
import { CONTENT_LEVELS, formatDate } from "@/lib/labels";
import { Tag } from "../ui";
import { OutboundLink, SourceList } from "./source-list";

function Points({ title, items, note }: { title: string; items: string[]; note?: string }) {
  return (
    <section>
      <h2 className="text-lg">{title}</h2>
      {note && <p className="mt-1 text-sm text-muted">{note}</p>}
      <ul className="mt-3 list-disc space-y-2 pl-5">
        {items.map((item) => (
          <li key={item}>{item}</li>
        ))}
      </ul>
    </section>
  );
}

function Paragraph({ title, children }: { title: string; children: string }) {
  return (
    <section>
      <h2 className="text-lg">{title}</h2>
      <p className="mt-3">{children}</p>
    </section>
  );
}

/** Everything below the title. The editor preview renders exactly this. */
export function ResourceView({
  content,
  sources,
}: {
  content: PlatformContent | PersonContent;
  sources: Source[];
}) {
  return (
    <div className="max-w-prose space-y-9">
      <div className="space-y-3 text-sm">
        <div className="flex flex-wrap gap-2">
          <Tag>{content.kind === "platform" ? content.category : content.strategy_family}</Tag>
          <Tag>{`Nivel ${CONTENT_LEVELS[content.level].toLowerCase()}`}</Tag>
        </div>
        <p>
          <OutboundLink href={content.official_url || "#"}>
            {content.kind === "platform" ? "Página oficial" : "Fuente principal"}
          </OutboundLink>
          {content.checked_on && (
            <span className="text-muted"> · Revisado el {formatDate(content.checked_on)}</span>
          )}
        </p>
      </div>

      {content.kind === "platform" ? (
        <>
          <Paragraph title="Para quién">{content.audience}</Paragraph>
          <Points title="Para qué sirve" items={content.uses} />
          <Paragraph title="Precio y licencia">{content.pricing}</Paragraph>
        </>
      ) : (
        <>
          <Points title="Qué enseña" items={content.teachings} />
          <Points
            title="Reglas que se pueden observar"
            note="Lo bastante concretas para que dos personas lleguen a la misma respuesta."
            items={content.observable_rules}
          />
          <Points
            title="Lo que queda a criterio de cada uno"
            note="Partes que un programa no puede comprobar sin inventar una definición."
            items={content.discretionary}
          />
        </>
      )}
      <Points title="Límites y riesgos" items={content.limitations} />
      <Paragraph title="Si lo aplicas a Small Caps">{content.small_caps}</Paragraph>
      {content.kind === "person" && (
        <section className="rounded-xl border border-line-strong p-5">
          <h2 className="text-lg">Resultados que afirma, sin verificar</h2>
          <ul className="mt-3 list-disc space-y-2 pl-5">
            {content.unverified_claims.map((claim) => (
              <li key={claim}>{claim}</li>
            ))}
          </ul>
          <p className="mt-3 text-sm text-muted">
            SmallCap Lab no usa estas cifras para ordenar ni recomendar a nadie.
          </p>
        </section>
      )}
      <section>
        <h2 className="text-lg">Fuentes</h2>
        <SourceList sources={sources} />
      </section>
    </div>
  );
}
