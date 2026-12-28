import { expect, test } from "@playwright/test";
import { admin, login, newAccount, register } from "./helpers";

test("alta, onboarding, salida y regreso desde otro dispositivo", async ({ page, browser }) => {
  const ana = newAccount("ana");
  await register(page, ana);

  await page.getByRole("radio", { name: /Empiezo desde cero/ }).check();
  await page.getByRole("checkbox", { name: "Gestionar el riesgo" }).check();
  await page.getByLabel("¿Cuánto tiempo tienes?").selectOption("120");
  await page.getByRole("button", { name: "Guardar y continuar" }).click();
  await expect(page.getByText(/lee el aviso de riesgos/)).toBeVisible();
  await page.getByRole("checkbox", { name: /He leído/ }).check();
  await page.getByRole("button", { name: "Guardar y continuar" }).click();

  await expect(page).toHaveURL(/\/app$/);
  await expect(page.getByText("Empiezo desde cero")).toBeVisible();
  await expect(page.getByText("4 de 12")).toBeVisible();

  await page.getByRole("button", { name: "Cerrar sesión" }).click();
  await expect(page).toHaveURL(/\/login$/);
  await page.goto("/app");
  await expect(page).toHaveURL(/\/login\?motivo=sesion$/);

  const phone = await (await browser.newContext()).newPage();
  await login(phone, ana);
  await expect(phone.getByText("2 h a la semana")).toBeVisible();
});

test("las preguntas se pueden omitir y completar después en Ajustes", async ({ page }) => {
  await register(page, newAccount("omite"));
  await page.getByRole("checkbox", { name: /He leído/ }).check();
  await page.getByRole("button", { name: "Omitir preguntas" }).click();
  await expect(page.getByText("Sin indicar")).toHaveCount(3);

  await page.getByRole("link", { name: "Ajustes" }).click();
  await page.getByRole("radio", { name: /Conozco lo básico/ }).check();
  await page.getByRole("button", { name: "Guardar cambios" }).click();
  await expect(page.getByText("Cambios guardados.")).toBeVisible();
  await page.reload();
  await expect(page.getByRole("radio", { name: /Conozco lo básico/ })).toBeChecked();
});

test("si se sigue navegando mientras se guarda, no se vuelve atrás", async ({ page }) => {
  await register(page, newAccount("prisa"));
  let release = () => {};
  const held = new Promise<void>((resolve) => (release = resolve));
  await page.route("**/api/v1/me/onboarding", async (route) => {
    await held;
    await route.continue();
  });
  await page.getByRole("checkbox", { name: /He leído/ }).check();
  await page.getByRole("button", { name: "Omitir preguntas" }).click();
  await page
    .getByRole("navigation", { name: "Principal" })
    .getByRole("link", { name: "Mercado" })
    .click();
  await expect(page.getByTestId("as-of")).toBeVisible();
  const saved = page.waitForResponse("**/api/v1/me/onboarding");
  release();
  expect((await saved).status()).toBe(200);
  await page.waitForTimeout(1000); // time for a late redirect to show up
  await expect(page).toHaveURL(/\/market/);
});

test("dos personas no ven los datos de la otra", async ({ page, browser }) => {
  const [ana, bruno] = [newAccount("ana"), newAccount("bruno")];
  await register(page, ana);
  await page.getByRole("radio", { name: /Tengo experiencia/ }).check();
  await page.getByRole("checkbox", { name: /He leído/ }).check();
  await page.getByRole("button", { name: "Guardar y continuar" }).click();
  await expect(page.getByText("Tengo experiencia")).toBeVisible();

  const other = await (await browser.newContext()).newPage();
  await register(other, bruno);
  await other.goto("/app");
  await expect(other.getByText("Cuéntanos desde dónde partes")).toBeVisible();
  await expect(other.getByText("Tengo experiencia")).toHaveCount(0);
  await other.goto("/settings/profile");
  await expect(other.getByText("Este dispositivo")).toBeVisible();
  await expect(other.getByRole("listitem").filter({ hasText: "Última actividad" })).toHaveCount(1);
});

test("cerrar otra sesión expulsa de verdad a ese dispositivo", async ({ page, browser }) => {
  const ana = newAccount("ana");
  await register(page, ana);
  const other = await (await browser.newContext()).newPage();
  await login(other, ana);
  await expect(other).toHaveURL(/\/app$/);

  await page.goto("/settings/profile");
  await page.getByRole("button", { name: /Cerrar la sesión de/ }).click();
  await expect(page.getByRole("button", { name: /Cerrar la sesión de/ })).toHaveCount(0);
  await other.reload();
  await expect(other).toHaveURL(/\/login\?motivo=sesion$/);
});

test("credenciales incorrectas y correo duplicado muestran un error claro", async ({ page }) => {
  await login(page, newAccount("nadie"));
  await expect(page.getByText("Correo o contraseña incorrectos.")).toBeVisible();
  expect(page.url()).not.toContain("password");

  await page.goto("/register");
  await page.getByLabel("Correo").fill(admin.email);
  await page.getByLabel("Contraseña").fill("una-clave-cualquiera-larga");
  await page.getByRole("button", { name: "Crear cuenta" }).click();
  await expect(page.getByText("Ya existe una cuenta con este correo.")).toBeVisible();
});

test("la sección de cuentas es solo para administración", async ({ page, browser }) => {
  await register(page, newAccount("curiosa"));
  await page.goto("/admin/users");
  await expect(page.getByText("No tienes acceso a esta página")).toBeVisible();
  await expect(page.getByRole("link", { name: "Gestión" })).toHaveCount(0);

  const office = await (await browser.newContext()).newPage();
  await login(office, admin);
  await office.getByRole("link", { name: "Gestión" }).click();
  await office.getByRole("link", { name: "Cuentas" }).click();
  await expect(office.getByRole("listitem").filter({ hasText: admin.email })).toBeVisible();
});

test("si la API no responde se explica y no se finge normalidad", async ({ page }) => {
  await page.goto(`${process.env.E2E_DOWN_URL}/app`);
  await expect(page.getByRole("heading", { name: "El servidor no responde" })).toBeVisible();
});

test("una ruta inexistente muestra la página 404", async ({ page }) => {
  const response = await page.goto("/backtests");
  expect(response?.status()).toBe(404);
  await expect(page.getByText("Esta página no existe")).toBeVisible();
});
