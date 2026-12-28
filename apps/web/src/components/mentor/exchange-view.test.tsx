import { render, screen } from "@testing-library/react";
import { expect, it } from "vitest";
import type { Exchange } from "@/lib/api/types";
import { ExchangeView } from "./exchange-view";

const BASE: Exchange = {
  id: "11111111-1111-4111-8111-111111111111",
  question: "¿Qué es el float?",
  outcome: "references",
  fallback: "not_configured",
  segments: [],
  citations: [
    {
      position: 1,
      kind: "term",
      slug: "float",
      module_code: null,
      title: "Float",
      section: "Definición",
      excerpt: "Acciones disponibles.",
      version: 1,
      current: true,
    },
  ],
  sources: [],
  quiz_modules: [],
  created_at: "2026-01-02T10:00:00Z",
};

it("never presents passages as an AI answer", () => {
  render(<ExchangeView exchange={BASE} />);
  screen.getByText(/copiado tal cual/);
  expect(screen.queryByText(/escrita por una IA/)).toBeNull();
  expect(screen.getByRole("link", { name: "Float" }).getAttribute("href")).toBe("/glossary/float");
});

it("labels the AI answer, links its citations and shows its text without interpreting it", () => {
  const text = "Es la parte pública <b>[pulsa](https://example.com)</b>";
  const segments = [{ text, citations: [1] }];
  render(<ExchangeView exchange={{ ...BASE, outcome: "answered", fallback: null, segments }} />);
  screen.getByText("Respuesta escrita por una IA");
  screen.getByText(text, { exact: false });
  expect(screen.queryByRole("link", { name: "pulsa" })).toBeNull();
  expect(screen.getByRole("link", { name: "Ver la cita 1" }).getAttribute("href")).toBe(
    `#${BASE.id}-1`,
  );
});

it("marks quoted examples as synthetic", () => {
  const citations = [{ ...BASE.citations[0]!, section: "Ejemplo y precauciones" }];
  render(<ExchangeView exchange={{ ...BASE, citations }} />);
  screen.getByText("SINTÉTICO/DEMO");
});

it("says why the AI answer is missing and when a citation is outdated", () => {
  const citations = [{ ...BASE.citations[0]!, current: false }];
  render(<ExchangeView exchange={{ ...BASE, fallback: "budget", citations }} />);
  screen.getByText(/límite de gasto/);
  screen.getByText(/El contenido ha cambiado/);
});
