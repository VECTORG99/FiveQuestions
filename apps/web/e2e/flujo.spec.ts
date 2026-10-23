import { expect, test } from "@playwright/test";

import { escanear } from "./accesibilidad";
import { generarItinerario, irAlItinerario, verResumen } from "./pantallas";

/** Criterios de #36: el flujo feliz y el de editar respuestas, contra la API real. #34 deja las preguntas completas. */

test("flujo feliz: de las cinco preguntas al itinerario", async ({ page }) => {
  await verResumen(page);

  await expect(page.getByRole("heading", { name: "Revisa tus respuestas" })).toBeVisible();
  await expect(page.getByText("Alergia alimentaria: gluten")).toBeVisible();
  await expect(page.getByRole("link", { name: "Cambiar presupuesto" })).toHaveAttribute(
    "href",
    "/preguntas?paso=p2&volver=resumen",
  );

  await generarItinerario(page);

  await expect(page.getByRole("heading", { name: "Tu viaje a Valdivia" })).toBeVisible();
  await expect(page.getByText("2 días, 2 personas")).toBeVisible();
  await expect(
    page.getByRole("list", { name: "Tus respuestas" }).getByText("Naturaleza", { exact: true }),
  ).toBeVisible();
  await expect(
    page.getByRole("list", { name: "Tus respuestas" }).getByText("Sin gluten", { exact: true }),
  ).toBeVisible();
  await expect(page.getByRole("tab", { name: "Día 1" })).toHaveAttribute("aria-selected", "true");
  // Cada ítem de la tarjeta trae su «Por qué».
  const tarjetas = page.getByRole("article");
  for (const tarjeta of await tarjetas.all()) await expect(tarjeta).toContainText("Por qué:");
  await page.getByRole("tab", { name: "Día 2" }).click();
  await expect(page.getByRole("tab", { name: "Día 2" })).toHaveAttribute("aria-selected", "true");
});

test("editar respuestas deja el itinerario desactualizado y regenerado queda vigente", async ({ page }) => {
  await irAlItinerario(page);
  const anterior = page.url();

  await page.getByRole("link", { name: "Cambiar respuestas" }).first().click();
  await expect(page).toHaveURL(/\/resumen$/);
  await page.getByRole("link", { name: "Cambiar días" }).click();
  await expect(page).toHaveURL(/\/preguntas\?paso=duracion&volver=resumen/);
  await expect(page.getByRole("radio", { name: "2 días" })).toBeChecked();
  await page.getByRole("radio", { name: "3 días" }).check();
  await page.getByRole("button", { name: "Ver resumen" }).click();
  await expect(page).toHaveURL(/\/resumen$/);
  await expect(page.getByRole("definition").filter({ hasText: "3 días" }).first()).toBeVisible();

  await generarItinerario(page);
  await expect(page.getByText("3 días, 2 personas")).toBeVisible();
  await expect(page.getByRole("status")).toHaveCount(0); // el itinerario nuevo no está desactualizado

  await page.goto(anterior);
  await expect(page.getByRole("status")).toHaveText(/Cambiaste tus respuestas/);
  await expect(page.getByRole("link", { name: "Armar uno nuevo" })).toBeVisible();
});

test("el cuestionario se completa solo con teclado", async ({ page }) => {
  await page.goto("/preguntas");
  await expect(page.getByRole("heading", { name: "¿Cuántos días vas a estar en Valdivia?" })).toBeFocused();

  await page.waitForLoadState("networkidle"); // que la pantalla ya esté hidratada
  await page.getByRole("button", { name: "Volver" }).focus(); // foco de partida
  await page.keyboard.press("Tab"); // primera opción
  await expect(page.getByRole("radio", { name: "1 día" })).toBeFocused();
  await page.keyboard.press("Space");
  await expect(page.getByRole("radio", { name: "1 día" })).toBeChecked();
  await expect(page.getByRole("button", { name: "Continuar" })).toBeEnabled();
  await page.keyboard.press("Tab");
  await expect(page.getByRole("button", { name: "Continuar" })).toBeFocused();
  await page.keyboard.press("Enter");
  await expect(page).toHaveURL(/\/preguntas\?paso=p1$/);
});

test("recuperar el itinerario sin el token de esta pestaña lo dice claramente", async ({ page, context }) => {
  await irAlItinerario(page);
  const nueva = await context.newPage();
  await nueva.goto(page.url());

  await expect(nueva.getByText("Este itinerario solo se puede ver en la pestaña donde lo armaste.")).toBeVisible();
});

test.describe("accesibilidad", () => {
  test("0 errores de axe en inicio, preguntas, resumen e itinerario", async ({ page }) => {
    await page.goto("/");
    await escanear(page, "inicio");
    await page.goto("/preguntas");
    await escanear(page, "preguntas");
    await verResumen(page);
    await escanear(page, "resumen");
    await generarItinerario(page);
    await escanear(page, "itinerario");
  });
});
