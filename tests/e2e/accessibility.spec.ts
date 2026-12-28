import AxeBuilder from "@axe-core/playwright";
import { expect, test, type Page } from "@playwright/test";
import { admin, login, newAccount, register } from "./helpers";

async function audit(page: Page, path: string) {
  for (const theme of ["dark", "light"]) {
    await page
      .context()
      .addCookies([{ name: "scl_theme", value: theme, url: process.env.E2E_BASE_URL }]);
    await page.goto(path);
    await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
    await expect(page.locator("html")).toHaveAttribute("data-theme", theme);

    const { violations } = await new AxeBuilder({ page })
      .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"])
      .analyze();
    const summary = violations.map((v) => `${v.id}: ${v.nodes.map((n) => n.html).join(" | ")}`);
    expect(summary, `${path} (${theme})`).toEqual([]);

    const overflow = await page.evaluate(
      () => document.documentElement.scrollWidth - window.innerWidth,
    );
    expect(overflow, `${path} se desborda en horizontal`).toBeLessThanOrEqual(0);
  }
}

test("páginas públicas accesibles", async ({ page }) => {
  await audit(page, "/login");
  await audit(page, "/register");
});

test("páginas privadas accesibles", async ({ page }) => {
  test.slow();
  await register(page, newAccount("a11y"));
  await audit(page, "/onboarding");
  await page.getByRole("checkbox", { name: /He leído/ }).check();
  await page.getByRole("button", { name: "Omitir preguntas" }).click();
  await expect(page).toHaveURL(/\/app$/);
  for (const path of ["/app", "/academy", "/settings/profile"]) await audit(page, path);
});

test("página de administración accesible", async ({ page }) => {
  await login(page, admin);
  await expect(page).toHaveURL(/\/app$/);
  await audit(page, "/admin/users");
});

test("se puede iniciar sesión y navegar solo con teclado", async ({ page, isMobile }) => {
  test.skip(isMobile, "El recorrido con teclado se comprueba en escritorio");
  await page.goto("/login");
  await expect(page.getByRole("button", { name: "Iniciar sesión" })).toBeEnabled();
  await page.getByLabel("Correo").focus();
  await page.keyboard.type(admin.email);
  await page.keyboard.press("Tab");
  await page.keyboard.type(admin.password);
  await page.keyboard.press("Enter");
  await expect(page).toHaveURL(/\/app$/);
  await page.keyboard.press("Tab");
  await expect(page.getByRole("link", { name: "Saltar al contenido" })).toBeFocused();
});
