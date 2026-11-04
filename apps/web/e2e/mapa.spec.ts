import { expect, type Page, test } from "@playwright/test";

import { escanear } from "./accesibilidad";
import { irAlItinerario } from "./pantallas";

/**
 * Criterios de #77 contra la API real: el mapa del día con sus marcadores, el detalle con teclado, 0 errores de axe
 * y un aviso si no llegan las teselas. Las teselas son de un tercero: la prueba las sirve o las corta ella misma, para
 * no depender de su disponibilidad ni cargar sus servidores desde la CI.
 */

const TESELAS = "https://tile.openstreetmap.org/**";
// Un PNG de 1 × 1 píxel: basta para que MapLibre dé la tesela por cargada.
const TESELA = Buffer.from(
  "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg==",
  "base64",
);

async function servirTeselas(page: Page): Promise<void> {
  await page.route(TESELAS, (ruta) => ruta.fulfill({ contentType: "image/png", body: TESELA }));
}

async function abrirMapa(page: Page): Promise<void> {
  await page.getByRole("button", { name: "Ver mapa" }).click();
  await expect(page.getByRole("button", { name: "Ocultar mapa" })).toHaveAttribute("aria-expanded", "true");
}

test("el mapa muestra cada lugar del día y su detalle se abre con teclado", async ({ page }) => {
  await servirTeselas(page);
  await irAlItinerario(page);
  await abrirMapa(page);

  const seccion = page.getByRole("region", { name: "Lugares del día 1" });
  await expect(seccion.getByRole("region", { name: "Mapa del día 1" })).toBeVisible();
  await expect(seccion.getByRole("button", { name: "Acercar" })).toBeVisible();
  const marcadores = seccion.locator(".maplibregl-marker");
  await expect(marcadores.first()).toBeVisible();

  // Cada tarjeta del día está en algún marcador: el catálogo trae coordenadas para todos sus servicios.
  const titulos = await page.getByRole("article").getByRole("heading", { level: 3 }).allTextContents();
  const nombres = (await marcadores.evaluateAll((ms) => ms.map((m) => m.getAttribute("aria-label")))).join(" ");
  expect(titulos.length).toBeGreaterThan(0);
  for (const titulo of titulos) expect(nombres).toContain(titulo);
  await expect(seccion.getByText(/no tiene ubicación|no tienen ubicación/)).toHaveCount(0);

  await marcadores.first().focus();
  await page.keyboard.press("Enter");
  const detalle = page.locator(".maplibregl-popup");
  await expect(detalle).toContainText("Zona:");
  await expect(detalle.getByRole("button", { name: "Cerrar" })).toBeVisible();

  await escanear(page, "itinerario con el mapa abierto");
});

test("sin teselas el mapa avisa, la página sigue entera y «Reintentar» lo recupera", async ({ page }) => {
  await page.route(TESELAS, (ruta) => ruta.abort("internetdisconnected"));
  await irAlItinerario(page);
  await abrirMapa(page);

  const aviso = page.getByRole("alert").filter({ hasText: "No pudimos cargar el mapa" });
  await expect(aviso).toBeVisible();
  await expect(page.getByRole("article").first()).toBeVisible(); // las tarjetas del día siguen ahí
  await escanear(page, "itinerario con el aviso del mapa");

  await page.unroute(TESELAS);
  await servirTeselas(page);
  await page.getByRole("button", { name: "Reintentar" }).click();
  await expect(page.getByRole("region", { name: "Mapa del día 1" })).toBeVisible();
  await expect(aviso).toHaveCount(0);
});
