import { readFile } from "node:fs/promises";
import { expect, test, type Page } from "@playwright/test";
import { admin, login, newAccount, register } from "./helpers";

test("solo se ejecutan los scripts de la propia web", async ({ page }) => {
  const blocked: string[] = [];
  page.on("console", (message) => {
    if (/Content Security Policy/.test(message.text())) blocked.push(message.text());
  });
  const policies = new Set<string>();
  for (let visit = 0; visit < 2; visit++) {
    const response = await page.goto("/login");
    policies.add(response?.headers()["content-security-policy"] ?? "");
  }
  const [first, second] = policies;
  expect(second, "cada página usa un código distinto").toBeTruthy();
  const scripts = first!.split("; ").find((rule) => rule.startsWith("script-src "));
  expect(scripts).not.toContain("unsafe");

  await register(page, newAccount("csp"));
  for (const path of [
    "/app",
    "/academy/lesson/tipos-de-orden",
    "/glossary/float",
    "/mentor",
    "/market",
    "/market/screener",
    "/market/cases",
    "/market/quality",
    "/strategies",
    "/strategies/new?plantilla=trend_pullback_v1",
  ]) {
    await page.goto(path);
    await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
  }
  expect(blocked, "la política no estorba a la web").toEqual([]);

  const ran = await page.evaluate(() => {
    const script = document.createElement("div");
    script.innerHTML = `<img src="data:," onerror="window.injected = true">`;
    document.body.append(script);
    return new Promise((resolve) => setTimeout(() => resolve("injected" in window), 300));
  });
  expect(ran, "un script inyectado no se ejecuta").toBe(false);
  expect(blocked.length).toBeGreaterThan(0);
});

test("ningún campo acepta cambios que la página todavía no puede atender", async ({
  page,
  browser,
}) => {
  await login(page, admin);
  await expect(page).toHaveURL(/\/app$/);
  await page.goto("/admin/content");
  const editor = await page.getByRole("link", { name: "Float y dilución" }).getAttribute("href");
  // Without JavaScript the page stays as it is before React takes control.
  const context = await browser.newContext({
    javaScriptEnabled: false,
    storageState: await page.context().storageState(),
  });
  const slow = await context.newPage();
  for (const path of [
    "/onboarding",
    "/academy/lesson/tipos-de-orden",
    "/academy/lesson/splits-y-precios-ajustados",
    "/academy/lesson/gaps-spreads-y-costes",
    "/academy/checkpoint/A01",
    "/mentor",
    "/admin/content/new",
    "/admin/content/sources",
    editor!,
  ]) {
    await slow.goto(process.env.E2E_BASE_URL + path);
    const fields = slow.locator("input, select, textarea");
    expect(await fields.count(), path).toBeGreaterThan(0);
    await expect(fields.and(slow.locator(":enabled")), path).toHaveCount(0);
  }
  // The glossary search is a plain form that works on its own, so it is ready from the start.
  await slow.goto(process.env.E2E_BASE_URL + "/glossary");
  await expect(slow.locator("input:enabled")).toHaveCount(1);
  await context.close();
});

test("todo cabe en una pantalla de 320 px", async ({ page, isMobile }) => {
  test.skip(!isMobile, "Solo tiene sentido en móvil");
  test.slow();
  await page.setViewportSize({ width: 320, height: 640 });
  await login(page, admin);
  await expect(page).toHaveURL(/\/app$/);
  for (const path of [
    "/app",
    "/onboarding",
    "/academy",
    "/academy/course/A01",
    "/academy/lesson/tipos-de-orden",
    "/academy/lesson/float-y-dilucion",
    "/academy/lesson/ohlc-y-velas",
    "/academy/lesson/splits-y-precios-ajustados",
    "/academy/lesson/drawdown-y-perdidas",
    "/academy/lesson/gaps-spreads-y-costes",
    "/academy/checkpoint/A01",
    "/academy/resources",
    "/glossary",
    "/glossary/float",
    "/mentor?about=float",
    "/market?fecha=2022-03-15",
    "/market/screener?fecha=2022-03-15&cap_min=50&rvol_min=1&ver=excluidas",
    "/market/cases",
    "/market/quality",
    "/strategies",
    "/strategies/new?plantilla=trend_pullback_v1",
    "/market/symbol/d9a6576b-9f07-5378-8fdb-357869e711ad?fecha=2022-05-02",
    "/settings/profile",
    "/admin/users",
    "/admin/content",
  ]) {
    await page.goto(path);
    await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
    const wide = await page.evaluate(() => {
      const nav = Array.from(document.querySelectorAll("nav[aria-label=Principal] a"));
      return {
        page: document.documentElement.scrollWidth - window.innerWidth,
        nav: nav.filter((a) => a.scrollWidth > a.clientWidth).map((a) => a.textContent),
      };
    });
    expect(wide, path).toEqual({ page: 0, nav: [] });
  }
});

async function tabTo(page: Page, name: string | RegExp, role: "link" | "button" | "slider") {
  const target = page.getByRole(role, { name }).first();
  for (let press = 0; press < 60; press++) {
    if (await target.evaluate((element) => element === document.activeElement)) return target;
    await page.keyboard.press("Tab");
  }
  throw new Error(`No se llega con el tabulador a ${name}`);
}

test("leer, usar una figura, responder un test y preguntar, solo con teclado", async ({
  page,
  isMobile,
}) => {
  test.skip(isMobile, "El recorrido con teclado se comprueba en escritorio");
  test.slow();
  await register(page, newAccount("teclado"));
  await page.goto("/academy/lesson/tipos-de-orden");
  await page.keyboard.press("Tab");
  await page.keyboard.press("Enter"); // skip link
  await expect(page.locator("#contenido")).toBeFocused();

  const slider = await tabTo(page, /./, "slider");
  const before = await slider.inputValue();
  await page.keyboard.press("ArrowRight");
  expect(await slider.inputValue()).not.toBe(before);
  const outline = await slider.evaluate((element) => getComputedStyle(element).outlineStyle);
  expect(outline, "el foco se ve").not.toBe("none");

  await page.goto("/academy/checkpoint/A01");
  await expect(page.getByRole("button", { name: "Corregir el test" })).toBeEnabled();
  await page.getByRole("radio").first().focus();
  for (let question = 0; question < 6; question++) {
    await page.keyboard.press("Space");
    await page.keyboard.press("Tab");
  }
  await expect(page.getByRole("button", { name: "Corregir el test" })).toBeFocused();
  await page.keyboard.press("Enter");
  await expect(page.getByRole("heading", { level: 1 })).toHaveText(/^\d de 6 aciertos$/);

  await page.goto("/mentor");
  await expect(page.getByRole("button", { name: "Preguntar", exact: true })).toBeEnabled();
  await page.getByLabel("Tu pregunta").focus();
  await page.keyboard.type("¿Qué es el spread?");
  await page.keyboard.press("Tab");
  await page.keyboard.press("Enter");
  await expect(page.getByRole("article", { name: "¿Qué es el spread?" })).toBeFocused();
});

test("cambiar la contraseña, descargar los datos y borrar la cuenta", async ({ page, browser }) => {
  test.slow();
  const ana = newAccount("ana");
  await register(page, ana);
  const other = await (await browser.newContext()).newPage();
  await login(other, ana);
  await expect(other).toHaveURL(/\/app$/);

  await page.goto("/settings/profile");
  const change = async (current: string, next: string) => {
    await page.getByLabel("Contraseña actual").fill(current);
    await page.getByLabel("Contraseña nueva").fill(next);
    await page.getByRole("button", { name: "Cambiar contraseña" }).click();
  };
  await change("no-es-esta-clave", "una-clave-nueva-larga");
  await expect(page.getByText("La contraseña actual no es correcta.")).toBeVisible();
  await change(ana.password, "una-clave-nueva-larga");
  await expect(page.getByText("Contraseña cambiada.")).toBeVisible();
  await other.reload();
  await expect(other).toHaveURL(/\/login\?motivo=sesion$/);

  const downloading = page.waitForEvent("download");
  await page.getByRole("button", { name: "Descargar mis datos" }).click();
  const file = await (await downloading).path();
  const data = JSON.parse(await readFile(file, "utf8"));
  expect(data.account.email).toBe(ana.email);
  expect(data.notice).toContain("SINTÉTICO/DEMO");

  await page.getByText("Borrar mi cuenta", { exact: true }).click();
  await page.getByLabel("Escribe tu contraseña").fill("una-clave-nueva-larga");
  await page.getByRole("button", { name: "Borrar mi cuenta para siempre" }).click();
  await expect(page.getByText("Tu cuenta y tus datos se han borrado.")).toBeVisible();
  await login(page, { ...ana, password: "una-clave-nueva-larga" });
  await expect(page.getByText("Correo o contraseña incorrectos.")).toBeVisible();
});

test("un corte a mitad del test no borra las respuestas", async ({ page }) => {
  await register(page, newAccount("corte"));
  await page.goto("/academy/checkpoint/A01");
  await expect(page.getByRole("button", { name: "Corregir el test" })).toBeEnabled();
  for (const question of await page.locator("main fieldset").all())
    await question.getByRole("radio").first().check();

  const url = "**/api/v1/quizzes/A01/attempts";
  await page.route(url, (route) => route.fulfill({ status: 502, body: "Bad gateway" }));
  await page.getByRole("button", { name: "Corregir el test" }).click();
  await expect(page.getByText(/Algo ha fallado en el servidor/)).toBeVisible();
  await expect(page.getByRole("radio", { checked: true })).toHaveCount(6);
  await page.unroute(url);
  await page.getByRole("button", { name: "Corregir el test" }).click();
  await expect(page.getByRole("heading", { level: 1 })).toHaveText(/^\d de 6 aciertos$/);
});

test("si la sesión caduca a medias, se pide entrar de nuevo", async ({ page }) => {
  await register(page, newAccount("caduca"));
  await page.goto("/mentor");
  await page.getByLabel("Tu pregunta").fill("¿Qué es el float?");
  await page.context().clearCookies();
  await page.getByRole("button", { name: "Preguntar", exact: true }).click();
  await expect(page).toHaveURL(/\/login\?motivo=sesion$/);
  await expect(page.getByText("Necesitas iniciar sesión para ver esa página.")).toBeVisible();
});
