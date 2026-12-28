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
