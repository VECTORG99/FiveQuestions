import { expect, type Page } from "@playwright/test";

/** Caminos comunes de las pantallas, con datos que entrega la API real. */

export async function desdeInicioHastaP5(page: Page): Promise<void> {
  await page.goto("/");
  await page.getByRole("link", { name: "Empezar" }).click();
  // Espera a que el cuestionario llegue de la API: sin conexión, la pantalla muestra un aviso de error.
  await expect(page.getByRole("group", { name: "¿Cuántos días vas a estar en Valdivia?" })).toBeVisible();
  await page.getByText("2 días", { exact: true }).first().click();
  await page.getByRole("button", { name: "Continuar" }).click();
  await page.getByText("Dos personas", { exact: true }).first().click();
  await page.getByRole("button", { name: "Continuar" }).click();
  await page.getByText("Entre $150.000 y $400.000", { exact: true }).first().click();
  await page.getByRole("button", { name: "Continuar" }).click();
  await page.getByText("Naturaleza", { exact: true }).first().click();
  await page.getByRole("button", { name: "Continuar" }).click();
  await page.getByText("Alergia alimentaria", { exact: true }).first().click();
  await page.getByText("Gluten", { exact: true }).first().click();
  await page.getByText("Acepto que FiveQuestions").first().click();
  await page.getByRole("button", { name: "Continuar" }).click();
  await page.getByText("Descansar", { exact: true }).first().click();
}

export async function verResumen(page: Page): Promise<void> {
  await desdeInicioHastaP5(page);
  await page.getByRole("button", { name: "Ver resumen" }).click();
  await expect(page).toHaveURL(/\/resumen$/);
}

export async function generarItinerario(page: Page): Promise<void> {
  await page.getByRole("button", { name: "Ver mi itinerario" }).click();
  await expect(page).toHaveURL(/\/generando$/);
  await expect(page.getByRole("heading", { name: "Tu itinerario está listo" })).toBeVisible();
  await page.getByRole("link", { name: "Ver mi itinerario" }).click();
  await expect(page).toHaveURL(/\/itinerario\/[\w-]+$/);
}

export async function irAlItinerario(page: Page): Promise<void> {
  await verResumen(page);
  await generarItinerario(page);
}
