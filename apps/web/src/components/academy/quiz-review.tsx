import { Check, X } from "lucide-react";
import Link from "next/link";
import type { LessonSummary } from "@/lib/api/types";

export type ReviewedQuestion = {
  prompt: string;
  options: string[];
  correct: number;
  rationale: string;
  /** Missing in the editor preview, where nobody has answered. */
  chosen?: number;
  lesson?: Pick<LessonSummary, "slug" | "title"> | null;
};

function Option({
  text,
  isCorrect,
  isChosen,
}: {
  text: string;
  isCorrect: boolean;
  isChosen: boolean;
}) {
  const Icon = isCorrect ? Check : X;
  const notes = [isChosen && "tu respuesta", isCorrect && "correcta"].filter(Boolean).join(", ");
  return (
    <li
      className={`flex gap-3 rounded-lg border px-4 py-2.5 ${
        isCorrect ? "border-accent bg-accent-soft" : isChosen ? "border-danger" : "border-line"
      }`}
    >
      <span className="mt-1 size-4 shrink-0">
        {(isCorrect || isChosen) && (
          <Icon aria-hidden className={`size-4 ${isCorrect ? "text-accent" : "text-danger"}`} />
        )}
      </span>
      <span>
        {text}
        {notes && <span className="text-sm text-muted"> ({notes})</span>}
      </span>
    </li>
  );
}

/** Colour is never the only sign: each marked option also has an icon and a text note. */
export function QuizReview({ questions }: { questions: ReviewedQuestion[] }) {
  return (
    <ol className="max-w-prose space-y-10">
      {questions.map((question, index) => (
        <li key={index}>
          <h3 className="text-base">
            {index + 1}. {question.prompt}
          </h3>
          <ul className="mt-3 space-y-2">
            {question.options.map((option, position) => (
              <Option
                key={position}
                text={option}
                isCorrect={position === question.correct}
                isChosen={position === question.chosen}
              />
            ))}
          </ul>
          <p className="mt-3">{question.rationale}</p>
          {question.lesson && (
            <p className="mt-2 text-sm">
              Se explica en{" "}
              <Link
                href={`/academy/lesson/${question.lesson.slug}`}
                className="underline underline-offset-4"
              >
                {question.lesson.title}
              </Link>
            </p>
          )}
        </li>
      ))}
    </ol>
  );
}
