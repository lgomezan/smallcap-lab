"use client";

import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";
import { api } from "@/lib/api/client";
import { attempt } from "@/lib/api/errors";
import type { Quiz } from "@/lib/api/types";
import { formatList } from "@/lib/labels";
import { leaveTo } from "@/lib/leave";
import { useHydrated } from "@/lib/use-hydrated";
import { Button, FormError } from "../ui";

export function QuizForm({ quiz }: { quiz: Quiz }) {
  const router = useRouter();
  const hydrated = useHydrated();
  const [answers, setAnswers] = useState<(number | null)[]>(quiz.questions.map(() => null));
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const pending = answers.flatMap((answer, index) => (answer === null ? [index] : []));
    if (pending.length > 0) {
      const numbers = formatList(pending.map((index) => index + 1));
      setError(`Te falta responder: ${numbers}.`);
      event.currentTarget
        .querySelector<HTMLInputElement>(`input[name="question-${pending[0]}"]`)
        ?.focus();
      return;
    }
    setBusy(true);
    setError(null);
    const result = await attempt(
      api.POST("/api/v1/quizzes/{module_code}/attempts", {
        params: { path: { module_code: quiz.module_code } },
        body: { version: quiz.version, answers: answers as number[] },
      }),
    );
    if (result.ok && result.data) {
      router.push(`/academy/checkpoint/${quiz.module_code}/${result.data.id}`);
      return;
    }
    setBusy(false);
    if (result.ok) return;
    if (result.status === 401) leaveTo("/login?motivo=sesion");
    else setError(result.message);
  }

  return (
    <form method="post" noValidate onSubmit={submit} className="max-w-prose space-y-10">
      {quiz.questions.map((question, index) => (
        <fieldset key={index} disabled={!hydrated}>
          <legend className="font-medium">
            {index + 1}. {question.prompt}
          </legend>
          <div className="mt-3 space-y-2">
            {question.options.map((option, position) => (
              <label
                key={position}
                className="flex min-h-11 cursor-pointer items-start gap-3 rounded-lg border border-line px-4 py-2.5 hover:bg-raised has-checked:border-accent has-checked:bg-accent-soft"
              >
                <input
                  type="radio"
                  name={`question-${index}`}
                  className="mt-1.5 accent-(--accent)"
                  checked={answers[index] === position}
                  onChange={() =>
                    setAnswers(answers.map((answer, i) => (i === index ? position : answer)))
                  }
                />
                {option}
              </label>
            ))}
          </div>
        </fieldset>
      ))}
      <FormError message={error} />
      <Button type="submit" disabled={busy || !hydrated}>
        {busy ? "Corrigiendo…" : "Corregir el test"}
      </Button>
    </form>
  );
}
