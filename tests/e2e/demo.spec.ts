import { expect, test } from "@playwright/test";
import { answerQuiz, login, newAccount, register } from "./helpers";

/** The demonstration in docs/DEMO_E1.md, step by step. Keep both in line. */
test("demostración de E1: Ana aprende y Bruno no ve nada de ella", async ({ page, browser }) => {
  test.slow();
  const ana = newAccount("ana");

  await test.step("1. Ana crea su cuenta y empieza desde cero", async () => {
    await register(page, ana);
    await page.getByRole("radio", { name: /Empiezo desde cero/ }).check();
    await page.getByRole("checkbox", { name: /He leído/ }).check();
    await page.getByRole("button", { name: "Guardar y continuar" }).click();
    await expect(page.getByText("0 de 12 lecciones completadas")).toBeVisible();
  });

  await test.step("2. Lee la primera lección y la completa", async () => {
    await page.getByRole("link", { name: "Abrir la lección" }).click();
    await expect(page.getByRole("heading", { level: 1 })).toHaveText("Qué es una acción");
    await page.getByRole("checkbox", { name: /he hecho el ejercicio/ }).check();
    await page.getByRole("button", { name: "Marcar como completada" }).click();
    await expect(page.getByText("Lección completada")).toBeVisible();
  });

  await test.step("3. Busca «float» y pregunta al mentor", async () => {
    await page.getByRole("link", { name: "Glosario" }).click();
    await page.getByRole("searchbox").fill("float");
    await page.keyboard.press("Enter");
    await page
      .getByRole("main")
      .getByRole("link", { name: /^Float/ })
      .first()
      .click();
    await page.getByRole("link", { name: "Preguntar al mentor sobre este término" }).click();
    const question = "¿En qué se diferencia de capitalización?";
    await page.getByLabel("Tu pregunta").fill(question);
    await page.getByRole("button", { name: "Preguntar", exact: true }).click();
    const answer = page.getByRole("article", { name: question });
    await expect(answer.getByText(/Término del glosario/)).toHaveCount(2);
    await expect(answer.getByText(/Lección de A02/)).toBeVisible();
  });

  await test.step("4. El mentor no inventa un precio", async () => {
    const question = "¿A cuánto cotiza Tesla hoy?";
    await page.getByLabel("Tu pregunta").fill(question);
    await page.getByRole("button", { name: "Preguntar", exact: true }).click();
    const answer = page.getByRole("article", { name: question });
    await expect(answer.getByText("No dispongo de evidencia")).toBeVisible();
  });

  await test.step("5. Hace el test y ve las explicaciones", async () => {
    await page.goto("/academy/checkpoint/A01");
    await answerQuiz(page, 0);
  });

  await test.step("6. Sigue en otro dispositivo sin perder nada", async () => {
    const phone = await (await browser.newContext()).newPage();
    await login(phone, ana);
    await expect(phone.getByText("1 de 12 lecciones completadas")).toBeVisible();
    await expect(phone.getByText("Últimos tests")).toBeVisible();
  });

  await test.step("7. Bruno entra y empieza de cero", async () => {
    const bruno = await (await browser.newContext()).newPage();
    await register(bruno, newAccount("bruno"));
    await bruno.getByRole("checkbox", { name: /He leído/ }).check();
    await bruno.getByRole("button", { name: "Omitir preguntas" }).click();
    await expect(bruno.getByText("0 de 12 lecciones completadas")).toBeVisible();
    await bruno.goto("/mentor");
    await expect(bruno.getByText("Todavía no has preguntado nada.")).toBeVisible();
  });
});
