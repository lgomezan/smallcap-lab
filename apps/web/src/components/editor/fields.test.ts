import { expect, it } from "vitest";
import type { QuizContent, TermContent } from "@/lib/api/types";
import { cleanContent } from "./fields";

it("drops blank lines from text lists and leaves questions untouched", () => {
  const term = { kind: "term", aliases: [" stock ", "", "share"] } as unknown as TermContent;
  expect((cleanContent(term) as TermContent).aliases).toEqual(["stock", "share"]);

  const questions = [{ prompt: "¿?", options: ["a", ""], correct: 0, rationale: "" }];
  const quiz = { kind: "quiz", questions } as unknown as QuizContent;
  expect((cleanContent(quiz) as QuizContent).questions).toEqual(questions);
});
