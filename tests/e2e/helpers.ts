import { randomUUID } from "node:crypto";
import { expect, type Page } from "@playwright/test";

export type Account = { email: string; password: string };

export const newAccount = (name: string): Account => ({
  email: `${name}-${randomUUID()}@example.com`,
  password: `clave-de-prueba-${randomUUID()}`,
});

export const admin: Account = {
  email: process.env.E2E_ADMIN_EMAIL ?? "",
  password: process.env.E2E_ADMIN_PASSWORD ?? "",
};

async function submit(page: Page, account: Account, button: string) {
  await page.getByLabel("Correo").fill(account.email);
  await page.getByLabel("Contraseña").fill(account.password);
  await page.getByRole("button", { name: button }).click();
}

export async function register(page: Page, account: Account) {
  await page.goto("/register");
  await submit(page, account, "Crear cuenta");
  await expect(page).toHaveURL(/\/onboarding$/);
}

export async function login(page: Page, account: Account) {
  await page.goto("/login");
  await submit(page, account, "Iniciar sesión");
}

/** Picks the same position in every question and submits. */
export async function answerQuiz(page: Page, position: number) {
  const submit = page.getByRole("button", { name: "Corregir el test" });
  await expect(submit).toBeEnabled();
  for (const question of await page.locator("main fieldset").all())
    await question.getByRole("radio").nth(position).check();
  await submit.click();
  await expect(page.getByRole("heading", { level: 1 })).toHaveText(/^\d de \d aciertos$/);
}

export const step = (page: Page, name: string) => page.getByRole("button", { name }).click();
export const read = "He leído todas las reglas y son las que quiero";

/** From an example, only the data and the dates are left to decide. */
export async function saveExample(page: Page) {
  await page.goto("/strategies/new?plantilla=daily_momentum_breakout_v1");
  await step(page, "7. Periodo");
  await page.getByLabel("Datos").selectOption({ index: 1 });
  await step(page, "Repartir 70 % y 30 %");
  await step(page, "8. Revisión");
  await page.getByLabel(read).check();
  await step(page, "Guardar versión 1");
  await expect(page).toHaveURL(/\/strategies\/[0-9a-f-]{36}$/);
}

/** Asks for it and waits for the real worker to finish. */
export async function runBacktest(page: Page) {
  await page.getByRole("button", { name: "Hacer backtest" }).click();
  await expect(page).toHaveURL(/\/strategies\/backtests\/[0-9a-f-]{36}$/);
  await expect(page.getByRole("heading", { name: "Resultado", exact: true })).toBeVisible({
    timeout: 15_000,
  });
}
