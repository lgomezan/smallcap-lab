import { expect, test, type Page } from "@playwright/test";
import { newAccount, register } from "./helpers";

const at = (day: string, query = "") => `/market?datos=synthetic-market&fecha=${day}&q=${query}`;

/** Opens a company and returns everything the server sent, visible or not. */
async function open(page: Page, day: string, query: string, name: string) {
  await page.goto(at(day, query));
  await page.getByRole("link", { name }).click();
  await expect(page).toHaveURL(/\/market\/symbol\//);
  const response = await page.goto(page.url());
  await expect(page.getByRole("heading", { level: 1 })).toContainText(name);
  return response!.text();
}

const pricesOf = (page: Page) => page.locator("figure tbody tr");

test("una empresa renombrada: el nombre futuro no aparece por ningún sitio", async ({ page }) => {
  await register(page, newAccount("mercado"));
  const before = await open(page, "2022-02-28", "DM01", "Demo Compañía 01");
  expect(before).toContain("DM01");
  // The next session is only a date of the public calendar: it is the link to move forward.
  expect(before).not.toMatch(/DN01|Renombrada|2022-03-(0[2-9]|[1-3])|2022-0[4-9]/);
  await expect(page.getByLabel("Aviso sobre los datos")).toContainText("SINTÉTICO/DEMO");

  const company = new URL(page.url()).pathname;
  await page.getByRole("link", { name: "Sesión siguiente" }).click();
  await expect(page.getByRole("heading", { level: 1 })).toContainText("Demo Renombrada 01");
  expect(new URL(page.url()).pathname, "la dirección es la de la empresa").toBe(company);
  await expect(page.getByText("Desde el 4 de enero de 2021 hasta el 28 de febrero")).toBeVisible();
});

test("un ticker reutilizado lleva a dos empresas distintas", async ({ page }) => {
  await register(page, newAccount("mercado"));
  await page.goto(at("2021-08-02", "DM02"));
  await expect(page.locator("main li").filter({ hasText: "Demo Compañía" })).toHaveCount(1);
  await expect(page.locator("main")).toContainText("Demo Compañía 02");
  await page.goto(at("2022-02-02", "DM02"));
  await expect(page.locator("main")).toContainText("Demo Compañía 03");
  await expect(page.getByRole("link", { name: /Demo Compañía 02/ })).toContainText(
    "Excluida de bolsa",
  );
});

test("la exclusión de bolsa solo se cuenta cuando ya se había anunciado", async ({ page }) => {
  await register(page, newAccount("mercado"));
  const before = await open(page, "2022-03-09", "DM04", "Demo Compañía 04");
  expect(before).not.toMatch(/Adquisición|2022-06-2|Excluida|delisted/);
  await expect(page.getByText(/^Cifras a /).first()).toBeVisible();
  await expect(page.locator("main")).not.toContainText(/Exclusión|Anunciado/);

  await page.getByRole("link", { name: "Sesión siguiente" }).click();
  await expect(page.getByText("Exclusión de bolsa: Adquisición")).toBeVisible();
  await expect(page.getByText("Anunciado, aún no en vigor")).toBeVisible();

  await page.goto(page.url().replace("2022-03-10", "2022-12-01"));
  await expect(page.getByText("Excluida de bolsa", { exact: true })).toBeVisible();
  // The chart ends with the company, not with empty space.
  await expect(page.getByLabel("Sesión", { exact: true })).toHaveAttribute(
    "aria-valuetext",
    "17 jun 2022",
  );
});

test("sin ajustar y ajustado por splits", async ({ page }) => {
  await register(page, newAccount("mercado"));
  await open(page, "2022-05-02", "DM08", "Demo Compañía 08");
  await expect(page.getByText("Contadas antes del split del 2 de mayo de 2022")).toHaveCount(2);
  const chart = page.locator("figure");
  await expect(chart.locator("svg")).toContainText("Reverse split: 10 → 1");
  const close = chart.locator("dt", { hasText: /^Cierre$/ }).locator("+ dd");
  const change = chart.locator("dt", { hasText: "Cambio al cierre" }).locator("+ dd");
  await expect(change).toHaveText("No comparable");
  const today = await close.textContent();
  const number = async () =>
    Number((await close.textContent())!.replace(".", "").replace(",", "."));

  const slider = page.getByLabel("Sesión", { exact: true });
  await expect(slider).toBeEnabled();
  await slider.press("ArrowLeft");
  await expect(slider).toHaveAttribute("aria-valuetext", "29 abr 2022");
  const raw = await number();

  await page.getByRole("link", { name: "Ajustado por splits" }).click();
  await expect(change).not.toHaveText("No comparable");
  await expect(close).toHaveText(today!);
  await expect(slider).toBeEnabled();
  await slider.press("ArrowLeft");
  await expect(slider).toHaveAttribute("aria-valuetext", "29 abr 2022");
  expect((await number()) / raw).toBeCloseTo(10, 0);
});

test("lo desconocido se dice y los huecos no se rellenan", async ({ page }) => {
  await register(page, newAccount("mercado"));
  await open(page, "2022-03-15", "DM20", "Demo Compañía 20");
  const cap = page.locator("dt", { hasText: "Capitalización" }).locator("+ dd");
  await expect(cap).toHaveText("Desconocido en esa fecha");
  await page.goto(page.url().replace("2022-03-15", "2022-05-17"));
  await expect(cap).toContainText("USD");

  await open(page, "2021-11-12", "DM13", "Demo Compañía 13");
  await expect(page.locator("figcaption")).toContainText(
    "8 nov 2021 a 10 nov 2021 (3): motivo desconocido",
  );
});

test("la fecha se conserva y las fechas imposibles se explican", async ({ page }) => {
  await register(page, newAccount("mercado"));
  await page.getByRole("checkbox", { name: /He leído/ }).check();
  await page.getByRole("button", { name: "Omitir preguntas" }).click();
  await expect(page).toHaveURL(/\/app$/);
  await page
    .getByRole("navigation", { name: "Principal" })
    .getByRole("link", { name: "Mercado" })
    .click();
  await expect(page.getByTestId("as-of")).toContainText("30 dic 2022, 16:00");

  await page.getByLabel("Fecha", { exact: true }).fill("2022-03-13");
  await page.getByLabel("Ticker o nombre").fill("DM18");
  await page.getByRole("button", { name: "Ver esa fecha" }).click();
  await expect(page.getByText("Ese día la bolsa no abrió.")).toBeVisible();
  await page.getByRole("link", { name: /Demo Compañía 18/ }).click();
  await expect(page.getByLabel("Fecha", { exact: true })).toHaveValue("2022-03-13");
  await expect(pricesOf(page).first()).toContainText("11 mar 2022");
  await page.getByRole("link", { name: "1 año" }).click();
  await expect(page).toHaveURL(/periodo=1a/);
  await page.getByRole("button", { name: "Ver esa fecha" }).click();
  await expect(page).toHaveURL(/fecha=2022-03-13.*periodo=1a|periodo=1a.*fecha=2022-03-13/);
  await page.getByRole("link", { name: "Mercado histórico" }).click();
  await expect(page.getByLabel("Fecha", { exact: true })).toHaveValue("2022-03-13");

  await page.goto(at("2022-03-15", "DM18"));
  await page.getByRole("link", { name: "Sesión anterior" }).click();
  await expect(page.getByLabel("Ticker o nombre")).toHaveValue("DM18");
  await expect(page.getByTestId("as-of")).toContainText("14 mar 2022");
  await page.goto(at("1999-01-01"));
  await expect(page.getByText(/está fuera de los datos/)).toBeVisible();
  await page.goto(at("2022-03-15", "no-existe"));
  await expect(page.getByText(/No había ninguna empresa/)).toBeVisible();
});

test("antes de salir a bolsa, la empresa no existe", async ({ page }) => {
  await register(page, newAccount("mercado"));
  await open(page, "2022-02-01", "Demo Compañía 03", "Demo Compañía 03");
  await page.getByRole("link", { name: "Sesión anterior" }).click();
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("Sin datos en esa fecha");
  await expect(page.locator("main")).not.toContainText("Compañía 03");
  await page.goto("/market/symbol/nada");
  await expect(page.getByText("Esta página no existe")).toBeVisible();
});

test("un conjunto parcial avisa de lo que falta y uno bloqueado no se ofrece", async ({ page }) => {
  await register(page, newAccount("mercado"));
  await page.goto("/market");
  const warning = page.getByLabel("Aviso sobre los datos");
  await expect(warning).not.toContainText("Cobertura parcial");
  const datasets = page.getByLabel("Conjunto de datos");
  await expect(datasets.getByRole("option")).toHaveText([
    "Mercado sintético",
    "Proveedor simulado",
  ]);
  await datasets.selectOption("Proveedor simulado");
  await page.getByRole("button", { name: "Ver esa fecha" }).click();
  await expect(warning).toContainText("Cobertura parcial");
  await page.getByRole("link", { name: /Demo Compañía 05/ }).click();
  await expect(warning).toContainText("Cobertura parcial");
});
