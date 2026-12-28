import { readFile } from "node:fs/promises";
import { expect, test } from "@playwright/test";
import { newAccount, register, runBacktest, saveExample } from "./helpers";

/** The same steps as docs/DEMO_E3.md. */
test("demostración de E3: de unas reglas a un informe que no promete nada", async ({ page }) => {
  test.setTimeout(90_000);
  await register(page, newAccount("demo-e3"));
  await saveExample(page);
  const strategy = page.url();
  const main = page.getByRole("main");
  const slow = { timeout: 25_000 };

  // The final test waits for the rules.
  await page.getByRole("link", { name: "Poner a prueba el resultado" }).click();
  await expect(main.getByText("SINTÉTICO/DEMO", { exact: true })).toBeVisible();
  await expect(page.getByRole("heading", { level: 2 }).first()).toHaveText(
    "Ejercicio con datos inventados",
  );
  await expect(main.getByText(/^Antes haz el backtest de la parte de ajuste/)).toBeVisible();

  // Three costs, worked out by the real worker.
  await page.getByRole("button", { name: "Probar los costes que faltan" }).click();
  const costs = page.getByRole("region", { name: "Costes", exact: true });
  await expect(costs.getByRole("link", { name: /^Ver: / })).toHaveCount(3, slow);

  // Nearby values, with one's own among them.
  await page.getByRole("button", { name: /^Probar valores cercanos.*tiempo máximo/ }).click();
  const nearby = page.getByRole("region", { name: /tiempo máximo/ });
  await expect(nearby.getByRole("link", { name: /^Ver: / })).toHaveCount(5, slow);
  await expect(nearby.getByText("El tuyo")).toHaveCount(1);

  // The final test: only after saying so.
  const open = page.getByRole("button", { name: "Abrir la prueba final" });
  await expect(open).toBeDisabled();
  await page.getByRole("checkbox", { name: /Las reglas están decididas/ }).check();
  await open.click();
  const final = page.getByRole("region", { name: "Ajuste y prueba final" });
  await expect(final.getByRole("link", { name: /^Ver: / })).toHaveCount(2, slow);
  await expect(open).toHaveCount(0);

  // The report for another person.
  const downloading = page.waitForEvent("download");
  await page.getByRole("link", { name: "Descargar para leer" }).click();
  const download = await downloading;
  expect(download.suggestedFilename()).toMatch(/^informe-SINTETICO-DEMO-.*\.md$/);
  const report = await readFile(await download.path(), "utf8");
  expect(report).toMatch(/^# SINTÉTICO\/DEMO · Informe de «/);
  expect(report).toContain("7 de ajuste y 1 de prueba final");

  // Comparing.
  await page.goto(strategy);
  await page.getByRole("checkbox", { name: /^Comparar: .*Ajuste · Costes: base/ }).check();
  await page.getByRole("checkbox", { name: /^Comparar: .*Prueba final/ }).check();
  await page.getByRole("button", { name: "Comparar los marcados" }).click();
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("Comparar backtests");
  await expect(main.getByText(/No se comparan en igualdad: cambian las fechas\./)).toBeVisible();
  await expect(main.getByText("Las reglas son iguales.")).toBeVisible();

  // The journal.
  await page.goto(strategy);
  await page.getByRole("link", { name: "Diario de experimentos" }).click();
  await page.getByLabel("Backtest").selectOption({ index: 1 });
  await page.getByLabel("Qué querías saber").fill("Si aguanta fuera del ajuste");
  await page.getByLabel("Qué has aprendido").fill("Con datos inventados, solo el método");
  await page.getByLabel("Siguiente prueba").fill("Parar aquí");
  await page.getByRole("button", { name: "Guardar en el diario" }).click();
  await expect(
    page.getByRole("listitem").getByText(/^SINTÉTICO\/DEMO\. .*resultado neto/),
  ).toBeVisible();
});

test("comparar necesita entre dos y cuatro backtests", async ({ page }) => {
  await register(page, newAccount("comparar"));
  await page.goto("/strategies/backtests/compare");
  await expect(page.getByText("Has marcado 0.")).toBeVisible();
  await saveExample(page);
  await runBacktest(page);
  const id = page.url().split("/").at(-1)!;
  await page.goto(`/strategies/backtests/compare?run=${id}&run=${id}`);
  await expect(page.getByText("Has marcado 1.")).toBeVisible();
});
