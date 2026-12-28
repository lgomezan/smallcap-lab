import { randomUUID } from "node:crypto";
import { expect, test } from "@playwright/test";
import { admin, login, newAccount, register } from "./helpers";

test("una persona principiante lee, prueba la figura y sigue a la siguiente lección", async ({
  page,
}) => {
  await register(page, newAccount("lectora"));
  await page.getByRole("checkbox", { name: /He leído/ }).check();
  await page.getByRole("button", { name: "Omitir preguntas" }).click();
  await expect(page.getByText("4 de 12")).toBeVisible();
  await page.getByRole("link", { name: "Abrir la lección" }).click();
  await expect(page.getByRole("heading", { level: 1, name: "Qué es una acción" })).toBeVisible();

  const next = page.getByRole("navigation", { name: "Otras lecciones" });
  await next.getByRole("link", { name: /Siguiente/ }).click();
  await expect(page.getByRole("heading", { level: 1 })).toHaveText(
    "La bolsa, la sesión y el precio",
  );
  await next.getByRole("link", { name: /Siguiente/ }).click();
  await expect(page.getByRole("heading", { level: 1 })).toHaveText(/^Órdenes/);

  // The figure solves the exercise, and its answer matches the written solution.
  const figure = page.getByRole("figure");
  await expect(figure.getByText("SINTÉTICO/DEMO")).toBeVisible();
  await expect(figure.getByText("4,115")).toBeVisible();
  await figure.getByRole("slider", { name: "Acciones que compras" }).fill("700");
  await expect(figure.getByText("4,079")).toBeVisible();
  const solution = page.getByText("4,079", { exact: true }).last();
  await page.getByText("Ver la solución").click();
  await expect(solution).toBeVisible();

  const source = page.getByRole("link", { name: /Types of Orders/ });
  await expect(source).toHaveAttribute("href", /^https:\/\/www\.investor\.gov\//);
});

test("todas las lecciones publicadas se abren desde el mapa", async ({ page }) => {
  test.slow();
  await register(page, newAccount("mapa"));
  await page.goto("/academy");
  const courses = page.locator('main a[href^="/academy/course/"]');
  await expect(courses).toHaveCount(4);
  const paths = await courses.evaluateAll((links) => links.map((a) => a.getAttribute("href")!));
  let opened = 0;
  for (const path of paths) {
    await page.goto(path);
    // The list arrives after the page shell: reading it earlier finds nothing on a slow machine.
    await expect(page.getByRole("link", { name: "Empezar el módulo" })).toBeVisible();
    const lessons = await page
      .locator('main ol a[href^="/academy/lesson/"]')
      .evaluateAll((links) => links.map((a) => [a.getAttribute("href")!, a.textContent!] as const));
    for (const [href, title] of lessons) {
      await page.goto(href);
      await expect(page.getByRole("heading", { level: 1 })).toHaveText(title);
      await expect(page.getByRole("heading", { name: "Fuentes" })).toBeVisible();
      opened++;
    }
  }
  expect(opened).toBeGreaterThanOrEqual(12);
});

test("recursos: comparar, ver una ficha y volver a una lección", async ({ page }) => {
  await register(page, newAccount("recursos"));
  await page.goto("/academy");
  await page.getByRole("link", { name: "Recursos y referentes" }).click();
  const tools = page.getByRole("region", { name: "Comparativa de herramientas" });
  await expect(tools.getByRole("columnheader")).toHaveCount(4);
  const people = page.getByRole("region", { name: "Comparativa de metodologías" });
  for (const name of ["Nicolas Darvas", "William J. O'Neil", /Kullamägi/])
    await expect(people.getByRole("columnheader", { name })).toBeVisible();

  await people.getByRole("link", { name: "Nicolas Darvas" }).click();
  await expect(page.getByRole("heading", { name: /sin verificar/ })).toBeVisible();
  await expect(page.getByText(/fiscalía de Nueva York calificó/)).toBeVisible();
  await page.getByRole("link", { name: /Tendencia y volumen/ }).click();
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("Tendencia y volumen");
});

test("editar: el borrador no se ve hasta publicarlo y se puede volver atrás", async ({
  page,
  browser,
}) => {
  test.slow();
  page.on("dialog", (dialog) => void dialog.accept());
  const title = `Prueba editorial ${randomUUID().slice(0, 8)}`;
  const reader = await (await browser.newContext()).newPage();
  await register(reader, newAccount("lector"));

  await login(page, admin);
  await expect(page).toHaveURL(/\/app$/);
  await page.goto("/admin/content/new");
  await page.getByLabel("Tipo").selectOption("person");
  await page.getByLabel("Título").fill(title);
  await page.getByRole("button", { name: "Crear borrador" }).click();
  await expect(page.getByRole("heading", { level: 1 })).toHaveText(title);
  await expect(page.getByText(/^Para publicar falta:/)).toBeVisible();
  await expect(page.getByRole("button", { name: "Publicar" })).toBeDisabled();

  for (const [label, value] of [
    ["Resumen", "Resumen original"],
    ["Familia de estrategia", "Prueba"],
    ["Página oficial o fuente principal", "https://example.com/"],
    ["Fecha de revisión", "2026-12-28"],
    ["Qué enseña", "Una idea\n\nOtra idea"],
    ["Reglas que se pueden observar", "Una regla"],
    ["Lo que queda a criterio de cada uno", "Un criterio"],
    ["Resultados que afirma, sin verificar", "Nada"],
    ["Límites y riesgos", "Un límite"],
    ["Si se aplica a Small Caps", "Con cuidado"],
  ] as const)
    await page.getByLabel(label).fill(value);
  await page.getByRole("checkbox", { name: /What is Risk/ }).check();
  await page.getByRole("button", { name: "Guardar borrador" }).click();
  await expect(page.getByText(/Borrador guardado/)).toBeVisible();

  const slug = title.toLowerCase().replaceAll(" ", "-");
  await reader.goto(`/academy/resources/${slug}`);
  await expect(reader.getByText("Esta página no existe")).toBeVisible();

  await page.getByRole("button", { name: "Publicar" }).click();
  await expect(page.getByText("Publicada: versión 1")).toBeVisible();
  await reader.reload();
  await expect(reader.getByText("Resumen original")).toBeVisible();

  // Version 2 stays private until published; then version 1 is recovered as version 3.
  await page.getByLabel("Resumen").fill("Resumen nuevo");
  await page.getByRole("button", { name: "Guardar borrador" }).click();
  await expect(page.getByText("Borrador: versión 2")).toBeVisible();
  await reader.reload();
  await expect(reader.getByText("Resumen original")).toBeVisible();
  await page.getByRole("button", { name: "Publicar" }).click();
  await expect(page.getByText("Publicada: versión 2")).toBeVisible();
  await reader.reload();
  await expect(reader.getByText("Resumen nuevo")).toBeVisible();

  await page.getByRole("button", { name: "Cargar el texto" }).click();
  await expect(page.getByLabel("Resumen")).toHaveValue("Resumen original");
  await page.getByRole("button", { name: "Guardar borrador" }).click();
  await expect(page.getByText("Borrador: versión 3")).toBeVisible();

  await page.getByRole("button", { name: "Retirar" }).click();
  await expect(page.getByText("Sin publicar")).toBeVisible();
  await reader.reload();
  await expect(reader.getByText("Esta página no existe")).toBeVisible();
});

test("una cuenta normal no puede entrar en la edición", async ({ page }) => {
  await register(page, newAccount("curiosa"));
  for (const path of ["/admin/content", "/admin/content/new", "/admin/content/sources"]) {
    await page.goto(path);
    await expect(page.getByText("No tienes acceso a esta página")).toBeVisible();
  }
  await expect(page.getByRole("link", { name: "Contenido", exact: true })).toHaveCount(0);
});
