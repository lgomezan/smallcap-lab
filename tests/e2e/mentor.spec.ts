import { expect, test, type Page } from "@playwright/test";
import { newAccount, register } from "./helpers";

async function ask(page: Page, question: string) {
  await page.getByLabel("Tu pregunta").fill(question);
  await page.getByRole("button", { name: "Preguntar", exact: true }).click();
  const answer = page.getByRole("article", { name: question });
  await expect(answer).toBeVisible();
  return answer;
}

test("mentor sin IA: del término a la respuesta con citas, y de vuelta", async ({ page }) => {
  await register(page, newAccount("ana"));
  await page.goto("/glossary/float");
  await page.getByRole("link", { name: "Preguntar al mentor sobre este término" }).click();
  await expect(page.getByText("Modo sin IA.")).toBeVisible();
  await expect(page.getByText("Todavía no has preguntado nada.")).toBeVisible();

  const answer = await ask(page, "¿En qué se diferencia de capitalización?");
  await expect(answer.getByText("copiado tal cual")).toBeVisible();
  await expect(answer.getByText(/escrita por una IA/)).toHaveCount(0);
  await expect(answer.getByRole("link", { name: "Float", exact: true })).toBeVisible();
  await expect(answer.getByRole("link", { name: "test de A02" })).toBeVisible();
  await answer.getByText(/Fuentes originales/).click();
  await expect(answer.getByRole("link", { name: /se abre en otra pestaña/ }).first()).toBeVisible();

  await expect(answer).toBeInViewport();

  const unknown = await ask(page, "¿A cuánto cotiza Tesla hoy?");
  await expect(unknown.getByText("No dispongo de evidencia para responder a esto.")).toBeVisible();

  await page.reload();
  await expect(page.getByRole("article")).toHaveCount(2);
  await answer.getByRole("link", { name: "Float", exact: true }).click();
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("Float");
});

test("las preguntas son privadas y se pueden borrar", async ({ page, browser }) => {
  await register(page, newAccount("ana"));
  await page.goto("/mentor");
  await page.getByRole("button", { name: "¿Qué significa «Spread»?" }).click();
  await expect(page.getByRole("article")).toHaveCount(1);

  const other = await (await browser.newContext()).newPage();
  await register(other, newAccount("bruno"));
  await other.goto("/mentor");
  await expect(other.getByText("Todavía no has preguntado nada.")).toBeVisible();

  page.on("dialog", (dialog) => void dialog.accept());
  await page.getByRole("button", { name: "Borrar mis preguntas" }).click();
  await expect(page.getByRole("article")).toHaveCount(0);
  await page.reload();
  await expect(page.getByText("Todavía no has preguntado nada.")).toBeVisible();
});

test("lo que se escribe mientras llega la respuesta no se borra", async ({ page }) => {
  await register(page, newAccount("ana"));
  await page.goto("/mentor");
  let release = () => {};
  const held = new Promise<void>((resolve) => (release = resolve));
  await page.route("**/api/v1/mentor/chat", async (route) => {
    await held;
    await route.continue();
  });
  await page.getByRole("button", { name: "¿Qué significa «Spread»?" }).click();
  await page.getByLabel("Tu pregunta").fill("¿Qué es el volumen?");
  release();
  await expect(page.getByRole("article")).toHaveCount(1);
  await expect(page.getByLabel("Tu pregunta")).toHaveValue("¿Qué es el volumen?");
  await expect(page.getByRole("article").getByText("SINTÉTICO/DEMO")).toHaveCount(0);
});

test("si el mentor falla, la pregunta no se pierde", async ({ page }) => {
  await register(page, newAccount("ana"));
  await page.goto("/mentor");
  await page.route("**/api/v1/mentor/chat", (route) => route.abort());
  await page.getByLabel("Tu pregunta").fill("¿Qué es el volumen?");
  await page.getByRole("button", { name: "Preguntar", exact: true }).click();
  await expect(page.getByText("No hemos podido conectar con el servidor.")).toBeVisible();
  await expect(page.getByLabel("Tu pregunta")).toHaveValue("¿Qué es el volumen?");
  await page.unroute("**/api/v1/mentor/chat");
  await page.getByRole("button", { name: "Preguntar", exact: true }).click();
  await expect(page.getByRole("article", { name: "¿Qué es el volumen?" })).toBeVisible();
});
