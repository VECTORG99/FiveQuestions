import { randomUUID } from "node:crypto";

import { expect, test } from "@playwright/test";

import { escanear } from "./accesibilidad";
import { irAlItinerario } from "./pantallas";

/** Criterios de #38 contra el stack real: los errores se explican en español, sin trazas y con un camino de vuelta. */

test("una dirección que no existe responde 404 con una página en español", async ({ page }) => {
  const respuesta = await page.goto("/esta-pagina-no-existe");

  expect(respuesta?.status()).toBe(404);
  await expect(page.getByRole("heading", { level: 1, name: "No encontramos esta página" })).toBeVisible();
  await escanear(page, "página no encontrada");
  await page.getByRole("link", { name: "Volver al inicio" }).click();
  await expect(page).toHaveURL(/\/$/);
});

test("un itinerario que no existe lo dice con el mensaje de la API, sin trazas ni código de soporte", async ({ page }) => {
  await irAlItinerario(page); // deja la sesión de esta pestaña, con su token

  await page.goto(`/itinerario/${randomUUID()}`);

  const aviso = page.getByRole("alert").filter({ hasText: "No encontramos ese itinerario." });
  await expect(aviso).toBeVisible();
  await expect(aviso).not.toContainText("soporte"); // un 404 lo resuelve el turista: no hace falta el código
  await expect(page.getByRole("main")).not.toContainText(/Traceback|Error:|detail/);
  await escanear(page, "itinerario que no existe");
});
