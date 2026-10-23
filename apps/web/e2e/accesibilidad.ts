import AxeBuilder from "@axe-core/playwright";
import { expect, type Page } from "@playwright/test";

/** Criterio de #36: 0 errores de axe en las pantallas principales. */
export async function escanear(page: Page, nombre: string): Promise<void> {
  const resultados = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"]).analyze();

  expect(
    resultados.violations.map((v) => ({ id: v.id, impacto: v.impact, nodos: v.nodes.map((n) => n.target) })),
    `${nombre}: sin errores de axe`,
  ).toEqual([]);
}
