import { readFile } from "node:fs/promises";
import { expect, test, type Page } from "@playwright/test";
import { newAccount, register } from "./helpers";

const at = (day: string, limits = "") =>
  `/market/screener?datos=synthetic-market&fecha=${day}${limits && `&${limits}`}`;

const row = (page: Page, name: string) => page.getByRole("row").filter({ hasText: name });

async function saveAs(page: Page, name: string) {
  await page.getByLabel("Nombre de la búsqueda").fill(name);
  await page.getByRole("button", { name: "Guardar búsqueda" }).click();
  await expect(page).toHaveURL(/\/market\/screener\/runs\//);
  await expect(page.getByRole("heading", { level: 1 })).toHaveText(name);
}

test("buscar, guardar, comprobar, descargar y borrar", async ({ page }) => {
  await register(page, newAccount("screener"));
  await page.goto("/market?fecha=2022-03-15");
  await page.getByRole("link", { name: "Screener", exact: true }).click();
  await expect(page.getByLabel("Fecha", { exact: true })).toHaveValue("2022-03-15");
  await expect(page.getByText("Pon al menos un límite")).toBeVisible();

  await page.getByLabel("Precio de cierre, mínimo").fill("5");
  await page.getByLabel("Cambio en 5 sesiones, máximo").fill("0.5");
  await page.getByLabel("Ordenar por").selectOption("Precio de cierre");
  await page.getByRole("button", { name: "Buscar" }).click();
  await expect(page).toHaveURL(/precio_min=5/);
  await expect(page.getByLabel("Precio de cierre, mínimo")).toHaveValue("5");
  await expect(page.getByRole("heading", { name: /^\d+ cumplen$/ })).toBeVisible();
  await expect(page.getByLabel("Aviso sobre los datos")).toContainText("SINTÉTICO/DEMO");
  const found = page.getByRole("region", { name: "Tabla de instrumentos" });
  const names = await found.getByRole("rowheader").allTextContents();
  const prices = (await found.locator("tbody tr td:nth-child(2)").allTextContents()).map((text) =>
    Number(text.replace(".", "").replace(",", ".")),
  );
  expect(prices).toEqual([...prices].sort((a, b) => b - a));
  expect(Math.min(...prices)).toBeGreaterThanOrEqual(5);

  await saveAs(page, "Más de cinco dólares");
  await expect(found.getByRole("rowheader")).toHaveText(names);
  await page.getByRole("button", { name: "Repetir y comparar" }).click();
  await expect(page.getByText("Resultado idéntico")).toBeVisible();

  const waiting = page.waitForEvent("download");
  await page.getByRole("link", { name: "Descargar CSV" }).click();
  const download = await waiting;
  expect(download.suggestedFilename()).toBe("screener-2022-03-15.csv");
  const lines = (await readFile(await download.path(), "utf8")).trim().split("\r\n").slice(1);
  expect(lines).toHaveLength(60);
  for (const line of lines) expect(line).toMatch(/^SINTÉTICO\/DEMO,/);

  await page.getByRole("link", { name: "Cambiar los límites" }).click();
  await expect(page.getByLabel("Precio de cierre, mínimo")).toHaveValue("5");
  await expect(page.getByLabel("Cambio en 5 sesiones, máximo")).toHaveValue("0.5");
  await expect(page.getByLabel("Fecha", { exact: true })).toHaveValue("2022-03-15");
  await page.getByRole("link", { name: /Más de cinco dólares/ }).click();
  await page.getByRole("button", { name: "Borrar" }).click();
  await page.getByRole("button", { name: "Borrar para siempre" }).click();
  await expect(page.getByText("Todavía no has guardado ninguna.")).toBeVisible();
});

test("sin capitalización conocida, una empresa no pasa y se explica", async ({ page }) => {
  await register(page, newAccount("screener"));
  await page.goto(at("2022-05-16", "cap_min=0&orden=cap&ver=excluidas"));
  await expect(row(page, "Demo Compañía 20")).toContainText("Faltan datos para decidirlo");
  await expect(row(page, "Demo Compañía 20")).toContainText("no se conocía");
  await expect(row(page, "Capitalización: 0,00 M o más")).toContainText("Falta en algunas");
  await page.getByRole("link", { name: "Sesión siguiente" }).click();
  await expect(page.getByTestId("as-of")).toContainText("17 may 2022");
  await expect(page.getByLabel("Capitalización, mínimo"), "los límites siguen").toHaveValue("0");
  const matched = page.getByRole("region", { name: "Tabla de instrumentos" });
  const pages = [await matched.textContent()];
  await page.getByRole("link", { name: "Siguientes" }).click();
  await expect(page).toHaveURL(/pagina=2/);
  await expect(matched).not.toHaveText(pages[0]!);
  pages.push(await matched.textContent());
  expect(pages.join()).toContain("Demo Compañía 20");
});

test("nada de lo posterior llega a la página", async ({ page }) => {
  await register(page, newAccount("screener"));
  for (const view of ["", "&ver=excluidas"]) {
    const html = await (await page.goto(at("2022-02-28", `precio_min=0${view}`)))!.text();
    expect(html).toContain(view ? "DM02" : "DM01");
    expect(html).not.toMatch(/DN01|Renombrada|Adquisición/);
  }
  // Announced after the close of the 9th: only known on the 10th.
  await page.goto(at("2022-03-09", "precio_min=0"));
  await expect(row(page, "Demo Compañía 04")).not.toContainText("Evento anunciado");
  await page.goto(at("2022-03-10", "precio_min=0"));
  await expect(row(page, "Demo Compañía 04")).toContainText("Evento anunciado");
  await page.goto(at("2022-03-10", "precio_min=0&sin=announced_event&ver=excluidas"));
  await expect(row(page, "Demo Compañía 04")).toContainText("Tienen un aviso que has excluido");
});

test("lo que no se puede calcular y lo que no tiene sentido", async ({ page }) => {
  await register(page, newAccount("screener"));
  await page.goto(at("2021-01-08", "cambio20_min=-50"));
  await expect(page.getByText("No válido para esa fecha")).toBeVisible();
  await expect(page.getByText(/Ninguno cumplía esos límites/)).toBeVisible();
  await page.goto(at("2022-03-15", "precio_min=5&precio_max=1"));
  await expect(page.locator("main").getByRole("alert").first()).toContainText(
    "el mínimo es mayor que el máximo",
  );
  await expect(page.getByRole("heading", { name: /cumplen/ })).toHaveCount(0);
});

test("una búsqueda guardada es solo de quien la guardó", async ({ page, browser }) => {
  await register(page, newAccount("screener"));
  await page.goto(at("2022-03-15", "precio_min=1"));
  await saveAs(page, "Privada");
  const address = page.url();
  const other = await (await browser.newContext()).newPage();
  await register(other, newAccount("otra"));
  await other.goto(address);
  await expect(other.getByText("Esta página no existe")).toBeVisible();
  await other.goto("/market/screener");
  await expect(other.getByText("Todavía no has guardado ninguna.")).toBeVisible();
  await other.context().close();
});
