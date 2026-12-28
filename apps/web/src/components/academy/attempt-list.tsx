import Link from "next/link";
import type { AttemptSummary } from "@/lib/api/types";
import { formatDateTime } from "@/lib/labels";

export function AttemptList({
  attempts,
  titled,
}: {
  attempts: AttemptSummary[];
  titled?: boolean;
}) {
  return (
    <ul className="mt-3 divide-y divide-line border-y border-line">
      {attempts.map((attempt) => (
        <li key={attempt.id} className="py-3 text-sm">
          <Link
            href={`/academy/checkpoint/${attempt.module_code}/${attempt.id}`}
            className="font-medium underline underline-offset-4"
          >
            {titled && `${attempt.title}: `}
            {attempt.score} de {attempt.total} aciertos
          </Link>
          <span className="block text-muted">{formatDateTime(attempt.created_at)}</span>
        </li>
      ))}
    </ul>
  );
}
