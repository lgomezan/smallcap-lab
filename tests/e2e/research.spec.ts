import { readFile } from "node:fs/promises";
import { expect, test, type Page } from "@playwright/test";
import { newAccount, register } from "./helpers";

const FOLLOWING = "Revelar la sesión siguiente";

async function openCase(page: Page, day: string, company: string, title: string) {
  await page.goto(`/market?datos=synthetic-market&fecha=${day}&q=${encodeURIComponent(company)}`);
  await page.getByRole("link", { name: new RegExp(company) }).click();
  await page.getByLabel("Título del caso").fill(title);
  await page.getByRole("button", { name: "Abrir caso" }).click();
  await expect(page).toHaveURL(/\/market\/cases\//);
  await expect(page.getByRole("heading", { level: 1 })).toHaveText(title);
}

test("de la búsqueda a la hipótesis, y de ahí al desenlace sesión a sesión", async ({ page }) => {
  await register(page, newAccount("caso"));
  await page.goto("/market/screener?datos=synthetic-market&fecha=2022-03-09&precio_min=0");
  await page.getByLabel("Nombre de la búsqueda").fill("Punto de partida");
  await page.getByRole("button", { name: "Guardar búsqueda" }).click();
  await expect(page).toHaveURL(/\/runs\//);
  await page.getByRole("link", { name: /Demo Compañía 04/ }).click();
  await page.getByRole("link", { name: "3 meses" }).click();
  await expect(page).toHaveURL(/periodo=3m/);
  await page.getByLabel("Título del caso").fill("Compañía 04 en marzo");
  await page.getByRole("button", { name: "Abrir caso" }).click();
  await expect(page.getByRole("link", { name: "Punto de partida" })).toBeVisible();

  const asOf = page.getByTestId("as-of");
  await expect(asOf).toContainText("9 mar 2022");
  await expect(page.getByLabel("Aviso sobre los datos")).toContainText("SINTÉTICO/DEMO");
  await expect(page.getByText("Anunciado, aún no en vigor")).toHaveCount(0);
  await page.getByLabel("Hipótesis").fill("Seguirá plana");
  await page.getByLabel("Escenario contrario 1").fill("Que anuncien algo");
  await page.getByLabel("Escenario contrario 2").fill("Que caiga el volumen");
  await page.getByRole("button", { name: "Guardar notas" }).click();
  await expect(page.getByText("Guardado como versión 1.")).toBeVisible();

  await page.getByLabel("Observaciones").fill("A medio escribir");
  await page.getByRole("button", { name: FOLLOWING }).click();
  await expect(asOf).toContainText("10 mar 2022");
  await expect(page.getByText("Anunciado, aún no en vigor")).toBeVisible();
  await expect(page.locator("figure tbody tr").first()).toContainText("10 mar 2022");
  await expect(page.getByLabel("Observaciones")).toHaveValue("A medio escribir");
  await page.getByRole("button", { name: "Guardar notas" }).click();
  await expect(page.getByText("Guardado como versión 2.")).toBeVisible();
  const first = page.getByText(/Versión 1, viendo hasta el 9 de marzo de 2022/);
  await expect(page.getByText(/Versión 2, viendo hasta el 10 de marzo de 2022/)).toBeVisible();
  await first.click();
  await expect(page.getByText("Que caiga el volumen").last()).toBeVisible();
  const downloading = page.waitForEvent("download");
  await page.getByRole("link", { name: "Descargar estas notas" }).click();
  const download = await downloading;
  expect(download.suggestedFilename()).toMatch(/^notas-SINTETICO-DEMO-.*\.md$/);
  const written = await readFile(await download.path(), "utf8");
  expect(written).toContain("Compañía 04 en marzo");
  expect(written).toContain("> Que caiga el volumen");

  await page.reload();
  await expect(asOf, "no se vuelve atrás").toContainText("10 mar 2022");
  await page.getByRole("link", { name: "Casos" }).first().click();
  await expect(page.getByText(/2 versiones de las notas/)).toBeVisible();
  await expect(page.getByRole("link", { name: "Descargar todas las notas" })).toBeVisible();
  await page.getByRole("link", { name: /Compañía 04 en marzo/ }).click();
  await page.getByRole("button", { name: "Borrar caso" }).click();
  await page.getByRole("button", { name: "Borrar el caso y sus notas" }).click();
  await expect(page.getByText("Todavía no tienes ningún caso.")).toBeVisible();
});

test("lo que viene después no está en la página ni en lo que recibe el navegador", async ({
  page,
}) => {
  await register(page, newAccount("caso"));
  await openCase(page, "2022-02-28", "Demo Compañía 01", "Antes del cambio");
  const received: string[] = [];
  page.on("response", async (response) => {
    if (/html|json|component/.test(response.headers()["content-type"] ?? ""))
      received.push(await response.text().catch(() => ""));
  });
  await page.reload();
  await expect(page.getByRole("button", { name: FOLLOWING })).toBeEnabled();
  const before = received.join();
  expect(before).toContain("2022-02-28");
  expect(before).not.toMatch(/DN01|Renombrada|2022-03-\d\d|2022-1[0-2]-\d\d/);
  const axis = () => page.locator("figure svg text").allTextContents();
  const high = await axis();

  await page.getByRole("button", { name: FOLLOWING }).click();
  await expect(page.getByTestId("as-of")).toContainText("1 mar 2022");
  await expect(page.getByRole("heading", { level: 2, name: /DN01/ })).toBeVisible();
  expect(received.join()).not.toMatch(/2022-03-(0[2-9]|[123]\d)/);
  expect((await axis()).length).toBeGreaterThan(0);
  expect(high.join()).not.toContain("mar");
});

test("el caso avisa si se movió en otra pestaña y para al final de los datos", async ({
  page,
  context,
}) => {
  await register(page, newAccount("caso"));
  await openCase(page, "2022-12-28", "Demo Compañía 04", "Final");
  const other = await context.newPage();
  await other.goto(page.url());
  await other.getByRole("button", { name: FOLLOWING }).click();
  await expect(other.getByTestId("as-of")).toContainText("29 dic 2022");
  await page.getByRole("button", { name: FOLLOWING }).click();
  await expect(page.getByText(/ya estaba en otra sesión/)).toBeVisible();
  await expect(page.getByTestId("as-of")).toContainText("29 dic 2022");
  await page.getByRole("button", { name: "Revelar 5" }).click();
  await expect(page.getByTestId("as-of")).toContainText("30 dic 2022");
  await expect(page.getByText("Los datos terminan aquí")).toBeVisible();
});

test("un caso es solo de su dueña y la calidad se enseña tal cual", async ({ page, browser }) => {
  await register(page, newAccount("caso"));
  await openCase(page, "2022-03-15", "Demo Compañía 04", "Privado");
  const other = await (await browser.newContext()).newPage();
  await register(other, newAccount("otra"));
  await other.goto(page.url());
  await expect(other.getByText("Esta página no existe")).toBeVisible();
  await other.goto("/market/cases");
  await expect(other.getByText("Todavía no tienes ningún caso.")).toBeVisible();

  await other.getByRole("link", { name: "Calidad" }).click();
  await expect(other.getByText("Todavía no hay precios reales.")).toBeVisible();
  await expect(other.getByRole("heading", { name: "Fuentes" })).toHaveCount(0);
  await other.getByRole("link", { name: /Bloqueado/ }).click();
  await expect(other.getByText(/Bloqueado por fallos críticos/)).toBeVisible();
  await expect(other.getByText("Crítico").first()).toBeVisible();
  await expect(other.getByRole("button", { name: "Bloquear estos datos" })).toHaveCount(0);
  await other.context().close();
});
