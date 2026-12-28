import AxeBuilder from "@axe-core/playwright";
import { expect, test, type Page } from "@playwright/test";
import {
  admin,
  answerQuiz,
  login,
  newAccount,
  register,
  runBacktest,
  saveExample,
} from "./helpers";

async function auditHere(page: Page, label: string) {
  const { violations } = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"])
    .analyze();
  const summary = violations.map((v) => `${v.id}: ${v.nodes.map((n) => n.html).join(" | ")}`);
  expect(summary, label).toEqual([]);

  const overflow = await page.evaluate(
    () => document.documentElement.scrollWidth - window.innerWidth,
  );
  expect(overflow, `${label} se desborda en horizontal`).toBeLessThanOrEqual(0);
}

async function audit(page: Page, path: string) {
  for (const theme of ["dark", "light"]) {
    await page
      .context()
      .addCookies([{ name: "scl_theme", value: theme, url: process.env.E2E_BASE_URL }]);
    await page.goto(path);
    await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
    await expect(page.locator("html")).toHaveAttribute("data-theme", theme);

    await auditHere(page, `${path} (${theme})`);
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

test("Academy accesible", async ({ page }) => {
  test.setTimeout(90_000);
  await register(page, newAccount("a11y"));
  for (const path of [
    "/academy/course/A01",
    // One lesson per interactive figure.
    "/academy/lesson/tipos-de-orden",
    "/academy/lesson/float-y-dilucion",
    "/academy/lesson/ohlc-y-velas",
    "/academy/lesson/splits-y-precios-ajustados",
    "/academy/lesson/drawdown-y-perdidas",
    "/academy/lesson/gaps-spreads-y-costes",
    "/academy/resources",
    "/academy/resources/tradingview",
    "/academy/resources/nicolas-darvas",
  ])
    await audit(page, path);
});

test("mercado accesible", async ({ page }) => {
  test.slow();
  await register(page, newAccount("a11y"));
  const company = "/market/symbol/d9a6576b-9f07-5378-8fdb-357869e711ad";
  for (const path of [
    "/market?fecha=2022-03-15",
    "/market?fecha=2022-03-13&q=nada",
    `${company}?fecha=2022-05-02&periodo=3m`,
    `${company}?fecha=2022-05-02&periodo=2a&precio=ajustado`,
    "/market/filings?fecha=2022-05-02",
  ])
    await audit(page, path);
});

test("screener accesible", async ({ page }) => {
  test.slow();
  await register(page, newAccount("a11y"));
  const search = "/market/screener?fecha=2022-03-15&cap_min=50&precio_min=1";
  for (const path of [
    "/market/screener?precio_min=5&precio_max=1",
    `${search}&sin=recent_split`,
    `${search}&ver=excluidas`,
  ])
    await audit(page, path);
  await page.getByLabel("Nombre de la búsqueda").fill("Accesible");
  await page.getByRole("button", { name: "Guardar búsqueda" }).click();
  await expect(page).toHaveURL(/\/runs\//);
  await audit(page, new URL(page.url()).pathname);
});

test("casos y calidad accesibles", async ({ page }) => {
  test.slow();
  await register(page, newAccount("a11y"));
  await audit(page, "/market/cases");
  await page.goto("/market/symbol/d9a6576b-9f07-5378-8fdb-357869e711ad?fecha=2022-05-02");
  await page.getByLabel("Título del caso").fill("Accesible");
  await page.getByRole("button", { name: "Abrir caso" }).click();
  await expect(page).toHaveURL(/\/market\/cases\//);
  await page.getByLabel("Hipótesis").fill("Se lee bien");
  await page.getByRole("button", { name: "Guardar notas" }).click();
  await expect(page.getByText("Guardado como versión 1.")).toBeVisible();
  await audit(page, new URL(page.url()).pathname);
  await audit(page, "/market/quality");
  await page.getByRole("link", { name: /Bloqueado/ }).click();
  await expect(page.getByText(/fallos críticos/)).toBeVisible();
  await audit(page, new URL(page.url()).pathname);
});

test("estrategias accesibles", async ({ page }) => {
  test.slow();
  await register(page, newAccount("a11y"));
  await audit(page, "/strategies");
  await audit(page, "/strategies/new");
  await page.getByLabel("Hipótesis").fill("Rupturas del máximo de 20 sesiones con un stop");
  await page.getByRole("button", { name: "Buscar reglas" }).click();
  await expect(page.getByText("No se puede hacer aquí")).toBeVisible();
  await auditHere(page, "ideas");
  const steps = ["2. Universo", "3. Entrada", "5. Tamaño", "7. Periodo", "8. Revisión"];
  await page.goto("/strategies/new?plantilla=daily_momentum_breakout_v1");
  for (const name of steps) {
    await page.getByRole("button", { name }).click();
    if (name === "7. Periodo") {
      await page.getByLabel("Datos").selectOption({ index: 1 });
      await page.getByRole("button", { name: "Repartir 70 % y 30 %" }).click();
    }
    if (name === "8. Revisión") await page.getByLabel(/He leído/).check();
    await auditHere(page, name);
  }
  await page.getByRole("button", { name: "Guardar versión 1" }).click();
  await expect(page).toHaveURL(/\/strategies\/[0-9a-f-]{36}$/);
  await audit(page, new URL(page.url()).pathname);
});

test("backtest accesible", async ({ page }) => {
  test.setTimeout(60_000);
  await register(page, newAccount("a11y"));
  await saveExample(page);
  await runBacktest(page);
  const path = new URL(page.url()).pathname;
  for (const one of [path, `${path}/orders`, `${path}/trades/1`]) await audit(page, one);
  await page.goto(path);
  await page.getByText("Ver los datos en una tabla").click();
  await auditHere(page, "tabla del patrimonio");
  const link = page.getByRole("link", { name: "Anotar en el diario" });
  const journal = (await link.getAttribute("href"))!;
  await audit(page, journal);
  await audit(page, `${journal.split("/journal")[0]}/robustness?version=1`);
  await page.getByRole("button", { name: /^Probar valores cercanos.*tiempo máximo/ }).click();
  await expect(page.getByRole("region", { name: /tiempo máximo/ })).toBeVisible();
  await auditHere(page, "valores cercanos");
});

test("mentor accesible", async ({ page }) => {
  await register(page, newAccount("a11y"));
  await audit(page, "/mentor?about=float");
  await page.getByRole("button", { name: "¿Qué significa «Float»?" }).click();
  await expect(page.getByRole("article")).toBeVisible();
  await audit(page, "/mentor");
});

test("glosario y tests accesibles", async ({ page }) => {
  test.slow();
  await register(page, newAccount("a11y"));
  for (const path of ["/glossary", "/glossary?q=orden", "/glossary/float"]) await audit(page, path);
  await audit(page, "/academy/checkpoint/A02");
  await answerQuiz(page, 0);
  await audit(page, new URL(page.url()).pathname);
  // With something to show: a missed question and a finished attempt.
  await page.goto("/onboarding");
  await page.getByRole("checkbox", { name: /He leído/ }).check();
  await page.getByRole("button", { name: "Omitir preguntas" }).click();
  await expect(page.getByText("Últimos tests")).toBeVisible();
  for (const path of ["/app", "/academy/course/A02"]) await audit(page, path);
});

test("administración accesible", async ({ page }) => {
  test.slow();
  await login(page, admin);
  await expect(page).toHaveURL(/\/app$/);
  for (const path of ["/admin/users", "/admin/content", "/admin/content/new"])
    await audit(page, path);
  await audit(page, "/admin/content/sources");
  for (const name of ["Float y dilución", "Test: Leer un gráfico"]) {
    await page.goto("/admin/content");
    await audit(page, (await page.getByRole("link", { name }).getAttribute("href"))!);
  }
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
