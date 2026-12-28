import { expect, test } from "@playwright/test";
import { newAccount, register } from "./helpers";

test("los documentos de la SEC, tal como eran públicos cada día", async ({ page }) => {
  await register(page, newAccount("documentos"));
  await page.goto("/market");
  await page
    .getByRole("navigation", { name: "Secciones de Mercado" })
    .getByRole("link", { name: "Documentos" })
    .click();
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("Documentos de la SEC");
  await expect(page.getByText("Documentos reales y públicos.")).toBeVisible();

  await page.getByLabel("Empresa").selectOption("9999999901");
  await page.getByLabel("Fecha").fill("2022-04-19");
  await page.getByRole("button", { name: "Ver documentos" }).click();
  await expect(page).toHaveURL(/fecha=2022-04-19/);
  await expect(page.getByRole("heading", { level: 2 })).toHaveText(
    "Públicos al acabar el 19 de abril de 2022",
  );
  const documents = page.locator("main section li");
  await expect(documents.first()).toContainText("Informe anual");
  await expect(documents).toHaveCount(30);
  await expect(page.locator("main section")).not.toContainText(/8-K|DRS/);
  await page.getByRole("link", { name: "Más antiguos" }).click();
  await expect(documents).toHaveCount(11);

  await page.getByLabel("Fecha").fill("2022-04-20");
  await page.getByLabel("Tipo de documento").selectOption("8-K");
  await page.getByRole("button", { name: "Ver documentos" }).click();
  await expect(documents).toHaveCount(1);
  await expect(documents).toContainText("Aviso de exclusión");
  await expect(page.getByRole("link", { name: /Abrir en la SEC/ })).toHaveAttribute(
    "href",
    /^https:\/\/www\.sec\.gov\/Archives\//,
  );

  await page.getByLabel("Fecha").fill("1995-01-01");
  await page.getByRole("button", { name: "Ver documentos" }).click();
  await expect(page.getByText(/no tenía ningún documento/)).toBeVisible();
});
