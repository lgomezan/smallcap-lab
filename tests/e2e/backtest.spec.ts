import { readFile } from "node:fs/promises";
import { expect, test } from "@playwright/test";
import { newAccount, register, runBacktest, saveExample } from "./helpers";

test("de unas reglas guardadas a la cuenta exacta de una operación", async ({ page }) => {
  test.setTimeout(45_000);
  await register(page, newAccount("backtest"));
  await saveExample(page);
  await expect(page.getByText("Sin probar")).toBeVisible();
  await runBacktest(page);

  const main = page.getByRole("main");
  await expect(main.getByText("SINTÉTICO/DEMO", { exact: true }).first()).toBeVisible();
  await expect(main.getByText(/precios y las empresas son inventados/)).toBeVisible();
  await expect(main.getByText(/Es la parte de ajuste/)).toBeVisible();
  await expect(main.getByText("Patrimonio final − capital inicial.")).toBeVisible();
  await expect(main.getByText("No hay una fuente aprobada", { exact: false })).toBeVisible();

  const downloading = page.waitForEvent("download");
  await page.getByRole("link", { name: "Descargar todo (JSON)" }).click();
  const download = await downloading;
  expect(download.suggestedFilename()).toMatch(/^backtest-SINTETICO-DEMO-.*\.json$/);
  const file = JSON.parse(await readFile(await download.path(), "utf8"));
  expect(file.label).toBe("SINTETICO/DEMO");
  const [first] = file.outcome.trades;

  await page.getByRole("link", { name: `1. ${first.symbol}` }).click();
  await expect(page.getByRole("heading", { level: 1 })).toHaveText(`Operación 1: ${first.symbol}`);
  const moves = page.getByRole("region", { name: "Movimientos de dinero" });
  await expect(moves.getByRole("rowheader", { name: "Compra" })).toBeVisible();
  await expect(moves.getByRole("rowheader", { name: "Venta" })).toBeVisible();
  const written = Number(first.result).toFixed(2).replace(".", ",");
  await expect(moves.getByRole("row", { name: /Resultado neto/ })).toContainText(written);
  await page.getByRole("link", { name: "Ver la empresa como se conocía ese día" }).click();
  await expect(page.getByRole("heading", { level: 1 })).toContainText("Demo Compañía");
  await page.goBack();
  await page.getByRole("link", { name: "Operación siguiente" }).click();
  await expect(page.getByRole("heading", { level: 1 })).toHaveText(/^Operación 2: /);

  await page.getByRole("link", { name: "Backtest", exact: true }).click();
  await page.getByRole("link", { name: "Ver todas las órdenes" }).click();
  await page.getByRole("link", { name: /^Hechas \(/ }).click();
  await expect(page.getByRole("link", { name: /^Hecha el / }).first()).toBeVisible();
  await expect(page.getByText("No se hizo:")).toHaveCount(0);
});

test("el resultado queda guardado, se puede borrar y nadie más lo ve", async ({
  page,
  browser,
}) => {
  test.setTimeout(45_000);
  await register(page, newAccount("guardado"));
  await saveExample(page);
  const strategy = page.url();
  await page.getByRole("radio", { name: /^Estrés/ }).check();
  await runBacktest(page);
  const run = page.url();

  const other = await (await browser.newContext()).newPage();
  await register(other, newAccount("ajena"));
  for (const path of [run, `${run}/orders`, `${run}/trades/1`]) {
    await other.goto(path);
    await expect(other.getByText("Esta página no existe")).toBeVisible();
  }

  const size = page.viewportSize()!;
  await page.setViewportSize({ width: 320, height: 640 });
  // Also before the chart has measured its place, which on a slow computer takes a moment.
  await page.addInitScript(() => {
    if (location.hash !== "#sin-medir") return;
    window.ResizeObserver = class {
      observe() {}
      unobserve() {}
      disconnect() {}
    };
  });
  for (const path of [`${run}/orders`, `${run}/trades/1`, run, `${run}?pagina=1#sin-medir`]) {
    await page.goto(path);
    await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
    const wide = await page.evaluate(() => document.documentElement.scrollWidth);
    expect(wide, path).toBe(320);
  }
  await page.setViewportSize(size);

  await page.goto(strategy);
  await expect(page.getByText("Sin probar")).toHaveCount(0);
  await page.getByRole("link", { name: /Costes: estrés/ }).click();
  await expect(page).toHaveURL(run);
  await page.getByRole("button", { name: "Borrar backtest" }).click();
  await page.getByRole("button", { name: "Borrarlo para siempre" }).click();
  await expect(page).toHaveURL(/\/strategies\/[0-9a-f-]{36}\?version=1$/);
  await expect(page.getByRole("link", { name: /Costes: estrés/ })).toHaveCount(0);
});
