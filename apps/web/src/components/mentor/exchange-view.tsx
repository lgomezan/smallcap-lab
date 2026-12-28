import Link from "next/link";
import type { Citation, Exchange, Fallback } from "@/lib/api/types";
import { formatDateTime, KIND_LABELS } from "@/lib/labels";
import { Markdown } from "../academy/markdown";
import { SourceList } from "../academy/source-list";
import { Tag } from "../ui";

const FALLBACK: Record<Fallback, string> = {
  not_configured: "Esto es lo que dice la Academy, copiado tal cual:",
  budget:
    "La IA ha llegado a su límite de gasto de este mes. Mientras tanto, esto es lo que dice la Academy:",
  daily_limit:
    "Has usado todas las respuestas con IA de las últimas 24 horas. Esto es lo que dice la Academy:",
  provider_error: "El servicio de IA no ha respondido. Esto es lo que dice la Academy:",
  unverified:
    "Hemos descartado la respuesta de la IA porque no se podía comprobar con las fuentes. Esto es lo que dice la Academy:",
};

function citationPath({ kind, slug }: Citation): string {
  if (kind === "lesson") return `/academy/lesson/${slug}`;
  return kind === "term" ? `/glossary/${slug}` : `/academy/resources/${slug}`;
}

function CitationCard({ citation, anchor }: { citation: Citation; anchor: string }) {
  return (
    <li id={anchor} className="scroll-mt-6 rounded-lg border border-line p-4">
      <p className="flex flex-wrap items-baseline gap-x-2 text-sm">
        <span className="font-mono text-accent">[{citation.position}]</span>
        <Link
          href={citationPath(citation)}
          className="text-base font-medium underline underline-offset-4"
        >
          {citation.title}
        </Link>
        <span className="text-muted">
          {KIND_LABELS[citation.kind]}
          {citation.module_code && ` de ${citation.module_code}`} · {citation.section} · versión{" "}
          {citation.version}
        </span>
        {citation.section.startsWith("Ejemplo") && <Tag>SINTÉTICO/DEMO</Tag>}
      </p>
      {!citation.current && (
        <p className="mt-2 text-sm text-muted">
          El contenido ha cambiado desde entonces. Este es el texto que se citó.
        </p>
      )}
      <div className="mt-3 text-sm">
        <Markdown>{citation.excerpt}</Markdown>
      </div>
    </li>
  );
}

export function ExchangeView({ exchange }: { exchange: Exchange }) {
  const { id, outcome, fallback, segments, citations, sources, quiz_modules } = exchange;
  return (
    <article
      id={id}
      tabIndex={-1}
      aria-label={exchange.question}
      className="scroll-mt-4 border-t border-line pt-8 outline-none"
    >
      <h3 className="text-lg wrap-anywhere">{exchange.question}</h3>
      <p className="mt-1 text-sm text-muted">{formatDateTime(exchange.created_at)}</p>

      {outcome === "no_evidence" && (
        <div className="mt-4 space-y-2">
          <p className="font-medium">No dispongo de evidencia para responder a esto.</p>
          <p className="text-muted">
            La Academy no lo explica, y prefiero no inventarlo. Puedes preguntarlo con otras
            palabras o{" "}
            <Link href="/glossary" className="underline underline-offset-4">
              buscar en el glosario
            </Link>
            .
          </p>
        </div>
      )}

      {outcome === "answered" && (
        <div className="mt-4">
          <Tag>Respuesta escrita por una IA</Tag>
          {/* Plain text on purpose: nothing written by the model becomes a link or HTML. */}
          <p className="mt-3 whitespace-pre-line">
            {segments.map((segment, index) => (
              <span key={index}>
                {segment.text}
                {segment.citations.map((position) => (
                  <a
                    key={position}
                    href={`#${id}-${position}`}
                    aria-label={`Ver la cita ${position}`}
                    className="ml-0.5 font-mono text-sm text-accent underline underline-offset-4"
                  >
                    [{position}]
                  </a>
                ))}
              </span>
            ))}
          </p>
        </div>
      )}

      {outcome === "references" && <p className="mt-4">{FALLBACK[fallback ?? "not_configured"]}</p>}

      {citations.length > 0 && (
        <ul className="mt-4 space-y-3" aria-label="Fragmentos citados">
          {citations.map((citation) => (
            <CitationCard
              key={citation.position}
              citation={citation}
              anchor={`${id}-${citation.position}`}
            />
          ))}
        </ul>
      )}

      {quiz_modules.length > 0 && (
        <p className="mt-4 text-sm">
          Comprueba si lo has entendido:{" "}
          {quiz_modules.map((code, index) => (
            <span key={code}>
              {index > 0 && " · "}
              <Link
                href={`/academy/checkpoint/${code}`}
                className="font-medium underline underline-offset-4"
              >
                test de {code}
              </Link>
            </span>
          ))}
        </p>
      )}

      {sources.length > 0 && (
        <details className="mt-4">
          <summary className="cursor-pointer py-3 text-sm font-medium">
            Fuentes originales de estos textos ({sources.length})
          </summary>
          <SourceList sources={sources} />
        </details>
      )}
    </article>
  );
}
