"use client";

import type { ItemSummary, QuizQuestion } from "@/lib/api/types";
import { Button } from "../ui";

const BOX = "w-full rounded-lg border border-line-strong bg-surface px-3";
const MAX_QUESTIONS = 8;
const MAX_OPTIONS = 5;
const EMPTY: QuizQuestion = {
  prompt: "",
  options: ["", ""],
  correct: 0,
  rationale: "",
  lesson_slug: null,
};

function QuestionInput({
  number,
  question,
  lessons,
  onChange,
  onRemove,
}: {
  number: number;
  question: QuizQuestion;
  lessons: ItemSummary[];
  onChange: (question: QuizQuestion) => void;
  onRemove: () => void;
}) {
  const id = `question-${number}`;
  const { options, correct } = question;

  function removeOption(index: number) {
    // Keep the mark on the same answer when an earlier one disappears.
    const next = index === correct ? 0 : index < correct ? correct - 1 : correct;
    onChange({ ...question, options: options.filter((_, i) => i !== index), correct: next });
  }

  return (
    <fieldset className="space-y-4 rounded-xl border border-line p-5">
      <legend className="px-2 font-medium">Pregunta {number}</legend>
      <div>
        <label htmlFor={`${id}-prompt`} className="mb-1.5 block text-sm font-medium">
          Enunciado de la pregunta {number}
        </label>
        <textarea
          id={`${id}-prompt`}
          rows={2}
          maxLength={400}
          className={`${BOX} py-2 text-sm leading-6`}
          value={question.prompt}
          onChange={(event) => onChange({ ...question, prompt: event.target.value })}
        />
      </div>
      <div className="space-y-2">
        <p className="text-sm text-muted">Señala con el círculo la respuesta correcta.</p>
        {options.map((option, index) => (
          <div key={index} className="flex items-center gap-3">
            <input
              type="radio"
              name={`${id}-correct`}
              aria-label={`La respuesta ${index + 1} de la pregunta ${number} es la correcta`}
              className="size-5 shrink-0 accent-(--accent)"
              checked={index === correct}
              onChange={() => onChange({ ...question, correct: index })}
            />
            <input
              type="text"
              aria-label={`Respuesta ${index + 1} de la pregunta ${number}`}
              maxLength={400}
              className={`${BOX} min-h-11`}
              value={option}
              onChange={(event) =>
                onChange({
                  ...question,
                  options: options.map((old, i) => (i === index ? event.target.value : old)),
                })
              }
            />
            {options.length > 2 && (
              <Button
                variant="secondary"
                aria-label={`Quitar la respuesta ${index + 1} de la pregunta ${number}`}
                onClick={() => removeOption(index)}
              >
                Quitar
              </Button>
            )}
          </div>
        ))}
        {options.length < MAX_OPTIONS && (
          <Button
            variant="secondary"
            onClick={() => onChange({ ...question, options: [...options, ""] })}
          >
            Añadir respuesta
          </Button>
        )}
      </div>
      <div>
        <label htmlFor={`${id}-rationale`} className="mb-1.5 block text-sm font-medium">
          Explicación de la pregunta {number}
        </label>
        <textarea
          id={`${id}-rationale`}
          rows={3}
          maxLength={1000}
          className={`${BOX} py-2 text-sm leading-6`}
          value={question.rationale}
          onChange={(event) => onChange({ ...question, rationale: event.target.value })}
        />
      </div>
      <div>
        <label htmlFor={`${id}-lesson`} className="mb-1.5 block text-sm font-medium">
          Lección para repasar la pregunta {number}
        </label>
        <select
          id={`${id}-lesson`}
          className={`${BOX} min-h-11`}
          value={question.lesson_slug ?? ""}
          onChange={(event) => onChange({ ...question, lesson_slug: event.target.value || null })}
        >
          <option value="">Elige una lección</option>
          {lessons.map((lesson) => (
            <option key={lesson.slug} value={lesson.slug}>
              {lesson.module_code} · {lesson.title}
            </option>
          ))}
        </select>
      </div>
      <Button variant="secondary" onClick={onRemove}>
        Quitar la pregunta {number}
      </Button>
    </fieldset>
  );
}

export function QuestionsInput({
  value,
  lessons,
  onChange,
}: {
  value: QuizQuestion[];
  lessons: ItemSummary[];
  onChange: (value: QuizQuestion[]) => void;
}) {
  return (
    <section className="space-y-6" aria-label="Preguntas">
      <p className="text-sm text-muted">
        Entre 4 y 8 preguntas, todas con explicación y lección. Usa datos inventados.
      </p>
      {value.map((question, index) => (
        <QuestionInput
          key={index}
          number={index + 1}
          question={question}
          lessons={lessons}
          onChange={(next) => onChange(value.map((old, i) => (i === index ? next : old)))}
          onRemove={() => onChange(value.filter((_, i) => i !== index))}
        />
      ))}
      {value.length < MAX_QUESTIONS && (
        <Button variant="secondary" onClick={() => onChange([...value, EMPTY])}>
          Añadir pregunta
        </Button>
      )}
    </section>
  );
}
