import { expect, test, type Page } from "@playwright/test";

/** Criterios de #92: en el teléfono, cada alternativa va en su propia fila y su radio queda dentro de la tarjeta. */

const PREGUNTAS: { titulo: string; eleccion: string }[] = [
  { titulo: "¿Cuántos días vas a estar en Valdivia?", eleccion: "2 días" },
  { titulo: "¿Cuántas personas viajan?", eleccion: "Dos personas" },
  { titulo: "¿Cuál es el presupuesto estimativo con el cual cuentas?", eleccion: "Entre $150.000 y $400.000" },
  { titulo: "¿Qué les gustaría hacer?", eleccion: "Naturaleza" },
  { titulo: "¿Alguien del grupo necesita cuidados de salud?", eleccion: "No, nadie" },
  { titulo: "¿Cuál es el motivo principal del viaje?", eleccion: "Descansar" },
];

async function revisarAlternativas(page: Page, titulo: string): Promise<void> {
  const grupo = page.getByRole("group", { name: titulo });
  await expect(grupo).toBeVisible();
  const caja = await grupo.locator("label").first().locator("xpath=..").boundingBox();
  const alternativas = await grupo.locator("label").all();
  expect(caja).not.toBeNull();
  for (const alternativa of alternativas) {
    const tarjeta = await alternativa.boundingBox();
    const radio = await alternativa.locator('input[type="radio"]').boundingBox();
    expect(tarjeta && radio && caja).toBeTruthy();
    if (!tarjeta || !radio || !caja) return;
    // Una por fila: la tarjeta ocupa todo el ancho del grupo de alternativas.
    expect(Math.abs(tarjeta.width - caja.width)).toBeLessThan(1);
    // El radio queda dentro de su tarjeta.
    expect(radio.x).toBeGreaterThanOrEqual(tarjeta.x);
    expect(radio.x + radio.width).toBeLessThanOrEqual(tarjeta.x + tarjeta.width);
  }
}

test("en el teléfono cada alternativa ocupa su fila y el radio no se sale de la tarjeta", async ({ page }, info) => {
  test.skip(info.project.name !== "movil", "el criterio es del teléfono; el escritorio mantiene sus columnas");

  await page.goto("/");
  await page.getByRole("link", { name: "Empezar" }).click();
  for (const { titulo, eleccion } of PREGUNTAS) {
    await revisarAlternativas(page, titulo);
    if (titulo === PREGUNTAS[0]?.titulo) {
      // La duración muestra sus alternativas con letra, de la A a la E.
      await expect(page.getByRole("group", { name: titulo }).locator("label > span[aria-hidden='true']")).toHaveText([
        "A",
        "B",
        "C",
        "D",
        "E",
      ]);
    }
    await page.getByText(eleccion, { exact: true }).first().click();
    if (titulo === "¿Alguien del grupo necesita cuidados de salud?") {
      // P4 pide el consentimiento con cualquier respuesta.
      const consentimiento = page.getByText("Acepto que ViajaTú");
      await expect(consentimiento).toBeVisible();
      await consentimiento.click();
    }
    await page.locator('form button[type="submit"]').click(); // «Continuar», o «Ver resumen» en la última
  }
  await expect(page.getByRole("heading", { name: "Revisa tus respuestas" })).toBeVisible();
});
