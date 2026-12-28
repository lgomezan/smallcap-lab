import { ExternalLink } from "lucide-react";
import type { Source } from "@/lib/api/types";
import { CONTENT_LEVELS, formatDate } from "@/lib/labels";

export function OutboundLink({ href, children }: { href: string; children: string }) {
  return (
    <a
      href={href}
      target="_blank"
      rel="noreferrer"
      className="font-medium underline underline-offset-4"
    >
      {children}
      <ExternalLink aria-hidden className="ml-1 inline size-3.5 align-baseline" />
      <span className="sr-only"> (se abre en otra pestaña)</span>
    </a>
  );
}

/** `detailed` adds what a learner needs to choose a source, not only to check a claim. */
export function SourceList({
  sources,
  detailed = false,
}: {
  sources: Source[];
  detailed?: boolean;
}) {
  return (
    <ul className="divide-y divide-line">
      {sources.map((source) => (
        <li key={source.id} className="py-3 text-sm">
          <OutboundLink href={source.url}>{source.title}</OutboundLink>
          <p className="mt-1 text-muted">
            {source.publisher}
            {source.language === "en" ? " · En inglés" : " · En español"}
            {detailed && ` · Nivel ${CONTENT_LEVELS[source.level].toLowerCase()}`}
            {" · "}
            {source.published_on
              ? `Publicada o actualizada el ${formatDate(source.published_on)}`
              : "Sin fecha visible"}
            {" · "}Consultada el {formatDate(source.checked_on)}
          </p>
          {detailed && source.small_cap_note && <p className="mt-1">{source.small_cap_note}</p>}
        </li>
      ))}
    </ul>
  );
}
