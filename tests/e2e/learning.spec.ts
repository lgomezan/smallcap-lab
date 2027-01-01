import { randomUUID } from "node:crypto";
import { expect, test, type Page } from "@playwright/test";
import { admin, answerQuiz, login, newAccount, register } from "./helpers";

async function start(page: Page, name: string) {
  const account = newAccount(name);
  await register(page, account);
  await page.getByRole("checkbox", { name: /He leído/ }).check();
  await page.getByRole("button", { name: "Omitir preguntas" }).click();
  await expect(page).toHaveURL(/\/app$/);
  return account;
}

async function completeLesson(page: Page) {
  await page.getByRole("checkbox", { name: /he hecho el ejercicio/ }).check();
  await page.getByRole("button", { name: "Marcar como completada" }).click();
  await expect(page.getByText("Lección completada")).toBeVisible();
}

const progress = (page: Page) => page.getByText(/de 12 lecciones completadas/);

test("de cero a completar un módulo, y seguir en otro dispositivo", async ({ page, browser }) => {
  test.slow();
  const ana = await start(page, "ana");
  await expect(progress(page)).toHaveText("0 de 12 lecciones completadas");

  await page.getByRole("link", { name: "Abrir la lección" }).click();
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("Qué es una acción");
  await expect(page.getByRole("button", { name: "Marcar como completada" })).toBeDisabled();
  await completeLesson(page);
  for (const title of ["La bolsa, la sesión y el precio", "Órdenes: cómo se compra y se vende"]) {
    await page.getByRole("link", { name: new RegExp(`Siguiente.*${title}`) }).click();
    await expect(page.getByRole("heading", { level: 1 })).toHaveText(title);
    await completeLesson(page);
  }

  await page.getByRole("link", { name: "Inicio" }).click();
  await expect(progress(page)).toHaveText("3 de 12 lecciones completadas");
  await page.getByRole("link", { name: "Hacer el test" }).click();

  // An incomplete test is not sent, and it says what is missing.
  await page.getByRole("radio", { name: "El 0,02 %" }).check();
  await page.getByRole("button", { name: "Corregir el test" }).click();
  await expect(page.getByText("Te falta responder: 2, 3, 4, 5 y 6.")).toBeVisible();

  for (const name of [
    "Las acciones ordinarias",
    "300 dólares", // wrong: the right one is 310
    "Hay menos participantes y el spread suele ser más amplio",
    "Limitada a 4,10; renuncio a la certeza de comprar",
    "Se activa y se vende cerca de 3,60",
  ])
    await page.getByRole("radio", { name, exact: true }).check();
  await page.getByRole("button", { name: "Corregir el test" }).click();
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("5 de 6 aciertos");
  await expect(page.getByText("300 dólares (tu respuesta)")).toBeVisible();
  await expect(page.getByText("310 dólares (correcta)")).toBeVisible();
  await expect(page.getByText(/Al comprar a mercado pagas el ask/)).toBeVisible();
  await page.reload();
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("5 de 6 aciertos");

  const phone = await (await browser.newContext()).newPage();
  await login(phone, ana);
  await expect(progress(phone)).toHaveText("3 de 12 lecciones completadas");
  await expect(phone.getByText("Para repasar, según tu último test")).toBeVisible();
  await expect(
    phone.getByRole("heading", { name: "Capitalización: el tamaño de una empresa" }),
  ).toBeVisible();
  await phone.getByRole("link", { name: "Academy" }).click();
  await expect(phone.getByRole("listitem").filter({ hasText: "A01" })).toContainText("Completado");
});

test("dos personas tienen progreso y tests distintos", async ({ page, browser }) => {
  test.slow();
  const other = await (await browser.newContext()).newPage();
  await Promise.all([start(page, "ana"), start(other, "bruno")]);

  await page.goto("/academy/lesson/capitalizacion");
  await completeLesson(page);
  await page.goto("/academy/checkpoint/A02");
  await answerQuiz(page, 0);
  const result = page.url();

  await other.goto("/app");
  await expect(progress(other)).toHaveText("0 de 12 lecciones completadas");
  await expect(other.getByText("Últimos tests")).toHaveCount(0);
  await other.goto(result);
  await expect(other.getByText("Esta página no existe")).toBeVisible();
  await other.goto("/academy/checkpoint/A02");
  await answerQuiz(other, 1);

  await page.goto("/app");
  await expect(progress(page)).toHaveText("1 de 12 lecciones completadas");
  await expect(page.getByRole("link", { name: /A02|aciertos/ })).toHaveCount(1);
});

test("una lección abierta queda en curso y la marca se puede quitar", async ({ page }) => {
  await start(page, "ana");
  await page.goto("/academy/lesson/ohlc-y-velas");
  await expect(page.getByRole("checkbox", { name: /he hecho el ejercicio/ })).toBeEnabled();
  const row = page.getByRole("main").getByRole("listitem").filter({ hasText: "OHLC y velas" });
  await expect(async () => {
    await page.goto("/academy/course/A03");
    await expect(row).toContainText("En curso", { timeout: 1_000 });
  }).toPass();

  await page.getByRole("link", { name: "Continuar el módulo" }).click();
  await completeLesson(page);
  await page.goto("/academy/course/A03");
  await expect(row).toContainText("Completada");
  await row.getByRole("link").click();
  await page.getByRole("button", { name: "Quitar la marca" }).click();
  await expect(page.getByRole("button", { name: "Marcar como completada" })).toBeVisible();
});

test("reiniciar el aprendizaje pide confirmación y lo deja a cero", async ({ page }) => {
  await start(page, "ana");
  await page.goto("/academy/lesson/capitalizacion");
  await completeLesson(page);
  await page.goto("/academy/checkpoint/A02");
  await answerQuiz(page, 0);

  await page.goto("/settings/profile");
  await page.getByRole("button", { name: "Reiniciar mi aprendizaje" }).click();
  await page.getByRole("button", { name: "No borrar" }).click();
  await page.goto("/app");
  await expect(progress(page)).toHaveText("1 de 12 lecciones completadas");

  await page.goto("/settings/profile");
  await page.getByRole("button", { name: "Reiniciar mi aprendizaje" }).click();
  await page.getByRole("button", { name: "Borrar mi avance y empezar de cero" }).click();
  await expect(page).toHaveURL(/\/app$/);
  await expect(progress(page)).toHaveText("0 de 12 lecciones completadas");
  await expect(page.getByText("Últimos tests")).toHaveCount(0);
  await expect(page.getByText("Tu punto de partida")).toBeVisible();
});

test("glosario: buscar sin acentos, ver el término y volver a la lección", async ({ page }) => {
  await start(page, "ana");
  await page.getByRole("link", { name: "Glosario", exact: true }).first().click();
  await expect(page.getByText(/^5\d términos/)).toBeVisible();
  await page.getByRole("searchbox", { name: "Buscar un término" }).fill("dilucion");
  await page.getByRole("button", { name: "Buscar" }).click();
  await expect(page).toHaveURL(/q=dilucion/);
  await page.getByRole("link", { name: "Dilución", exact: true }).click();
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("Dilución");
  await expect(page.getByText("SINTÉTICO/DEMO")).toBeVisible();
  await page.getByRole("link", { name: "Float y dilución" }).click();
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("Float y dilución");
  await expect(page.getByRole("link", { name: "Valor convertible" })).toBeVisible();

  await page.goto("/glossary?q=zzz");
  await expect(page.getByText("No hay ningún término con esas palabras.")).toBeVisible();
});

test("administración: un término nuevo y las preguntas de un test", async ({ page }) => {
  test.slow();
  page.on("dialog", (dialog) => void dialog.accept());
  const title = `Término ${randomUUID().slice(0, 8)}`;
  await login(page, admin);
  await expect(page).toHaveURL(/\/app$/);
  await page.goto("/admin/content/new");
  await page.getByLabel("Tipo").selectOption("term");
  await page.getByLabel("Título").fill(title);
  await page.getByRole("button", { name: "Crear borrador" }).click();
  await expect(page.getByRole("heading", { level: 1 })).toHaveText(title);
  await page.getByLabel("Definición corta").fill("Definición de prueba");
  await page.getByRole("button", { name: "Guardar borrador" }).click();
  await expect(page.getByText(/^Para publicar falta: Fuentes, Con más detalle/)).toBeVisible();

  // Drafts never reach the glossary.
  await page.goto(`/glossary?q=${encodeURIComponent(title)}`);
  await expect(page.getByText("0 términos")).toBeVisible();

  // Question editor, without saving: other tests use this quiz.
  await page.goto("/admin/content");
  await page.getByRole("link", { name: "Test: Riesgo y sesgos" }).click();
  await page.getByLabel("Enunciado de la pregunta 1").fill("¿Pregunta cambiada?");
  await page.getByRole("button", { name: "Quitar la respuesta 1 de la pregunta 1" }).click();
  await expect(
    page.getByRole("radio", { name: "La respuesta 3 de la pregunta 1 es la correcta" }),
  ).toBeChecked();
  await page.getByRole("button", { name: "Vista previa" }).click();
  await expect(page.getByText("1. ¿Pregunta cambiada?")).toBeVisible();
  await expect(page.getByText("El 40 % (correcta)")).toBeVisible();
});
