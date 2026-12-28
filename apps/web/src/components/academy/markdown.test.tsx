import { render, screen } from "@testing-library/react";
import { expect, it } from "vitest";
import { Markdown } from "./markdown";

it("never turns hostile text into active content", () => {
  const { container } = render(
    <Markdown>
      {`<script>alert(1)</script>

<img src=x onerror="alert(1)">

[trampa](javascript:alert(1)) ![pixel](https://example.com/p.png)`}
    </Markdown>,
  );
  expect(container.querySelector("script, img, [onerror]")).toBeNull();
  expect(screen.getByText("trampa").getAttribute("href") ?? "").not.toMatch(/javascript/);
});

it("renders tables, and headings below the page title", () => {
  render(<Markdown>{"### Tramos\n\n| A | B |\n|---|---|\n| 1 | 2 |"}</Markdown>);
  expect(screen.getByRole("heading", { level: 2, name: "Tramos" })).toBeTruthy();
  expect(screen.getAllByRole("cell")).toHaveLength(2);
});
