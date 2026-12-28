import { expect, test, type Page } from "@playwright/test";
import { newAccount, register } from "./helpers";

const step = (page: Page, name: string) => page.getByRole("button", { name }).click();
const read = "He leído todas las reglas y son las que quiero";

/** From an example, only the data and the dates are left to decide. */
async function saveExample(page: Page) {
  await page.goto("/strategies/new?plantilla=daily_momentum_breakout_v1");
  await step(page, "7. Periodo");
  await page.getByLabel("Datos").selectOption({ index: 1 });
  await step(page, "Repartir 70 % y 30 %");
  await step(page, "8. Revisión");
  await page.getByLabel(read).check();
  await step(page, "Guardar versión 1");
  await expect(page).toHaveURL(/\/strategies\/[0-9a-f-]{36}$/);
}

test("de una idea vaga a reglas exactas, sin rellenar nada por la persona", async ({ page }) => {
  await register(page, newAccount("idea"));
  await page.goto("/strategies");
  await expect(page.getByText("Los backtests todavía no están disponibles")).toBeVisible();
  await page.getByRole("link", { name: "Empezar de cero" }).click();

  await page.getByLabel("Nombre").fill("Ruptura con volumen");
  await page
    .getByLabel("Hipótesis")
    .fill(
      "Las rupturas con volumen anormal suben. Vendo si pierde la media de 10 sesiones. Con un stop loss.",
    );
  await step(page, "Buscar reglas");
  await expect(page.getByText("«rupturas» no es una regla.")).toBeVisible();
  await expect(page.getByText("No se puede hacer aquí")).toBeVisible();
  const doubt = page.getByText("«rupturas» no es una regla.").locator("..");
  await doubt
    .getByRole("button", { name: /^Añadir: / })
    .first()
    .click();
  await expect(page.getByRole("button", { name: /^Añadida: / })).toHaveCount(1);

  await step(page, "8. Revisión");
  await expect(page.getByText(/Todavía no se puede guardar/)).toBeVisible();
  await expect(page.getByLabel(read), "no se puede dar por revisado").toHaveCount(0);
  await expect(page.getByText("Tiempo máximo:")).toBeVisible();
  await page.getByRole("button", { name: "Ir a Universo" }).first().click();
  await expect(page.getByRole("heading", { name: "Universo", level: 2 })).toBeFocused();
  await expect(page.getByLabel("NASDAQ")).not.toBeChecked();

  // The same path to the end, with every decision made by the person.
  await page.getByLabel("NASDAQ").check();
  await page.getByLabel("Acción ordinaria").check();
  await step(page, "4. Salida");
  await page.getByLabel("Tiempo máximo (sesiones)").fill("10");
  await step(page, "5. Tamaño");
  await page.getByLabel("Capital inicial (USD)").fill("10000");
  await page.getByLabel("Máximo por posición (% del patrimonio)").fill("12,5");
  await page.getByLabel("Posiciones a la vez").fill("3");
  await page.getByLabel("Límite por volumen (%)").fill("1");
  await page.getByLabel("Sesiones del volumen medio").fill("20");
  await page.getByLabel("Si hay más señales que sitio").selectOption({ index: 1 });
  await step(page, "6. Costes");
  await page.getByLabel("Comisión por orden (USD)").fill("1");
  await page.getByLabel("Slippage optimista (%)").fill("0,1");
  await page.getByLabel("Slippage base (%)").fill("0,3");
  await page.getByLabel("Slippage de estrés (%)").fill("1");
  await step(page, "1. Idea");
  await page.getByLabel("Se descarta si").fill("No mejora el no hacer nada");
  await step(page, "7. Periodo");
  await page.getByLabel("Datos").selectOption({ index: 1 });
  await step(page, "Repartir 70 % y 30 %");
  await step(page, "8. Revisión");
  await expect(page.getByText("12,5 % del patrimonio")).toBeVisible();
  await page.getByLabel(read).check();
  await step(page, "Guardar versión 1");
  await expect(page.getByText(/Alguna regla salió de leer la hipótesis/)).toBeVisible();
});

test("cada cambio es una versión nueva y se ve qué ha cambiado", async ({ page }) => {
  await register(page, newAccount("versiones"));
  await saveExample(page);
  await expect(page.getByText("Versión 1 de 1")).toBeVisible();
  await expect(page.getByText(/SINTÉTICO\/DEMO: datos inventados/)).toBeVisible();
  await expect(page.getByText("En la apertura de la sesión siguiente").first()).toBeVisible();

  await page.getByRole("link", { name: "Crear versión nueva" }).click();
  await step(page, "8. Revisión");
  await expect(page.getByText("Las reglas son iguales.")).toBeVisible();
  await expect(page.getByLabel(read)).toHaveCount(0);
  await step(page, "4. Salida");
  await page.getByLabel("Tiempo máximo (sesiones)").fill("10");
  await step(page, "8. Revisión");
  const changes = page.getByRole("region", { name: "Cambios" });
  await expect(changes.getByRole("listitem")).toHaveCount(1);
  await expect(changes).toContainText("Antes: 15 sesiones");
  await expect(changes).toContainText("Ahora: 10 sesiones");
  await expect(page.getByRole("button", { name: "Guardar versión 2" })).toBeDisabled();
  await page.getByLabel(read).check();
  await step(page, "Guardar versión 2");
  await expect(page.getByText("Explica por qué cambias las reglas.")).toBeVisible();
  await page.getByLabel("Por qué la cambias").fill("Menos tiempo expuesto");
  await step(page, "Guardar versión 2");

  await expect(page.getByText("Versión 2 de 2")).toBeVisible();
  await expect(page.getByText("Motivo: Menos tiempo expuesto")).toBeVisible();
  await page.getByRole("link", { name: /^Versión 1 / }).click();
  await expect(page.getByText("Versión 1 de 2")).toBeVisible();
  await expect(page.getByText("15 sesiones, contando la de la compra")).toBeVisible();
  await expect(page.getByRole("link", { name: "Crear versión nueva" })).toHaveCount(0);

  const downloading = page.waitForEvent("download");
  await page.getByRole("link", { name: "Descargar" }).click();
  expect((await downloading).suggestedFilename()).toMatch(/^estrategia-.*-v1\.json$/);

  await page.getByRole("link", { name: "Duplicar" }).click();
  await page.getByLabel("Nombre").fill("La copia");
  await step(page, "8. Revisión");
  await page.getByLabel(read).check();
  await step(page, "Guardar versión 1");
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("La copia");
  await expect(page.getByRole("link", { name: "Ver la estrategia copiada" })).toBeVisible();
  await page.getByRole("button", { name: "Borrar estrategia" }).click();
  await page.getByRole("button", { name: "Borrarla con todas sus versiones" }).click();
  await expect(page).toHaveURL(/\/strategies$/);
  await expect(page.getByRole("link", { name: /Versión 2/ })).toHaveCount(1);
});

test("un caso de investigación se convierte en estrategia, y nadie más la ve", async ({
  page,
  browser,
}) => {
  await register(page, newAccount("formaliza"));
  await page.goto(
    "/market?datos=synthetic-market&fecha=2022-03-09&q=Demo%20Compa%C3%B1%C3%ADa%2004",
  );
  await page.getByRole("link", { name: /Demo Compañía 04/ }).click();
  await page.getByLabel("Título del caso").fill("El origen");
  await page.getByRole("button", { name: "Abrir caso" }).click();
  await page.getByLabel("Hipótesis").fill("Sube tras superar el máximo de 20 sesiones");
  await page.getByLabel("Escenario contrario 1").fill("Que caiga");
  await page.getByLabel("Escenario contrario 2").fill("Que no se mueva");
  await page.getByRole("button", { name: "Guardar notas" }).click();
  await expect(page.getByText("Guardado como versión 1.")).toBeVisible();
  await page.getByRole("link", { name: "Crear estrategia" }).click();
  await expect(page.getByText("Parte de tu caso «El origen».")).toBeVisible();
  await expect(page.getByLabel("Hipótesis")).toHaveValue(
    "Sube tras superar el máximo de 20 sesiones",
  );

  await saveExample(page);
  const other = await (await browser.newContext()).newPage();
  await register(other, newAccount("ajena"));
  const url = page.url();
  for (const path of [
    url,
    `${url}/edit`,
    url.replace(/strategies\/(.*)/, "strategies/new?copia=$1&version=1"),
  ]) {
    await other.goto(path);
    await expect(other.getByText("Esta página no existe")).toBeVisible();
  }
  await other.goto("/strategies");
  await expect(other.getByText("Todavía no tienes ninguna.", { exact: false })).toBeVisible();
});
