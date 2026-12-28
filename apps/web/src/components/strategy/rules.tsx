import type { StrategyReview } from "@/lib/api/types";

/** The rules in words, by section. The server writes them from the definition itself. */
export function RuleLines({ lines }: { lines: StrategyReview["lines"] }) {
  const sections = [...new Set(lines.map((line) => line.section))];
  return (
    <div className="space-y-6">
      {sections.map((section) => (
        <section key={section} aria-label={section}>
          <h3 className="font-medium">{section}</h3>
          <dl className="mt-2 divide-y divide-line border-y border-line text-sm">
            {lines
              .filter((line) => line.section === section)
              .map((line) => (
                <div
                  key={line.label}
                  className="grid gap-x-6 gap-y-1 py-2.5 sm:grid-cols-[14rem_1fr]"
                >
                  <dt className="text-muted">{line.label}</dt>
                  <dd className="min-w-0 break-words whitespace-pre-wrap">{line.text}</dd>
                </div>
              ))}
          </dl>
        </section>
      ))}
    </div>
  );
}

export function Checks({ checks }: { checks: StrategyReview["checks"] }) {
  const groups = [
    ["No se podrá simular con estos datos", checks.filter((c) => c.level === "blocks")],
    ["Ten en cuenta", checks.filter((c) => c.level === "warning")],
  ] as const;
  return groups.map(
    ([title, found], index) =>
      found.length > 0 && (
        <div
          key={title}
          className={`rounded-lg p-4 text-sm ${index === 0 ? "bg-danger-soft" : "bg-accent-soft"}`}
        >
          <p className="font-medium">{title}</p>
          <ul className="mt-2 list-disc space-y-1 pl-5">
            {found.map((check) => (
              <li key={check.message}>{check.message}</li>
            ))}
          </ul>
        </div>
      ),
  );
}

export function RuleChanges({ changes }: { changes: NonNullable<StrategyReview["changes"]> }) {
  if (changes.length === 0) return <p className="text-sm text-muted">Las reglas son iguales.</p>;
  return (
    <ul className="divide-y divide-line border-y border-line text-sm">
      {changes.map((change) => (
        <li key={change.section + change.label} className="py-3">
          <p className="font-medium">
            {change.section} · {change.label}
          </p>
          <p className="mt-1 break-words whitespace-pre-wrap text-muted">
            Antes: {change.before ?? "no estaba"}
          </p>
          <p className="mt-1 break-words whitespace-pre-wrap">
            Ahora: {change.after ?? "se ha quitado"}
          </p>
        </li>
      ))}
    </ul>
  );
}
