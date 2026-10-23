// @vitest-environment node
import { existsSync, readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

import { describe, expect, it } from "vitest";

/**
 * Verificación de #32: la paleta es la de la ficha del prototipo y cada par de texto y fondo que usan las pantallas
 * cumple el contraste AA de WCAG 2.1 (4,5:1 para texto y 3:1 para bordes, íconos y foco).
 */

const CSS = readFileSync(fileURLToPath(new URL("./tokens.css", import.meta.url)), "utf8");

function leerTokens(css: string): Map<string, string> {
  const crudos = new Map<string, string>();
  for (const [, nombre, valor] of css.matchAll(/(--[\w-]+)\s*:\s*([^;]+);/g)) {
    crudos.set(nombre!, valor!.trim());
  }
  const resolver = (valor: string, vistos: Set<string>): string => {
    const referencia = /^var\((--[\w-]+)\)$/.exec(valor)?.[1];
    if (!referencia) return valor;
    if (vistos.has(referencia) || !crudos.has(referencia)) throw new Error(`referencia inválida: ${referencia}`);
    return resolver(crudos.get(referencia)!, new Set([...vistos, referencia]));
  };
  return new Map([...crudos].map(([nombre, valor]) => [nombre, resolver(valor, new Set([nombre]))]));
}

const TOKENS = leerTokens(CSS);

function color(token: string): string {
  const valor = TOKENS.get(token);
  if (!valor || !/^#[0-9a-f]{6}$/i.test(valor)) throw new Error(`${token} no es un color hex de 6 dígitos`);
  return valor;
}

function luminancia(hex: string): number {
  const [r, g, b] = [1, 3, 5]
    .map((i) => parseInt(hex.slice(i, i + 2), 16) / 255)
    .map((c) => (c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4));
  return 0.2126 * r! + 0.7152 * g! + 0.0722 * b!;
}

export function contraste(primero: string, segundo: string): number {
  const [clara, oscura] = [luminancia(primero), luminancia(segundo)].sort((a, b) => b - a);
  return (clara! + 0.05) / (oscura! + 0.05);
}

// [texto, fondo, dónde se usa]
const PARES_DE_TEXTO: [string, string, string][] = [
  ["--color-superficie", "--color-rio", "botón principal y cabeceras"],
  ["--color-texto", "--color-coral", "chips e insignia «Valdivia»"],
  ["--color-texto", "--color-naranja", "estado «Dentro de tu presupuesto»"],
  ["--color-texto", "--color-fondo", "texto principal"],
  ["--color-texto", "--color-superficie", "tarjetas y opciones"],
  ["--color-texto", "--color-tinte-rio", "título de la opción elegida"],
  ["--color-texto", "--color-tinte-naranja", "avisos de privacidad y de dieta"],
  ["--color-superficie", "--color-texto", "pestaña del día activa"],
  ["--color-texto-secundario", "--color-fondo", "subtítulos"],
  ["--color-texto-secundario", "--color-superficie", "descripciones y horas"],
  ["--color-texto-secundario", "--color-tinte-rio", "descripción de la opción elegida"],
  ["--color-texto-secundario", "--color-borde", "botón desactivado"],
  ["--color-rio", "--color-superficie", "enlace «Cambiar»"],
  ["--color-rio", "--color-tinte-rio", "detalle de la opción elegida"],
  ["--color-texto", "--color-tinte-coral", "símbolo dentro del círculo de cada opción"],
];

// [elemento, fondo, dónde se usa]: bordes, íconos y foco (criterio 1.4.11)
const PARES_SIN_TEXTO: [string, string, string][] = [
  ["--color-control", "--color-superficie", "radio sin elegir"],
  ["--color-control", "--color-fondo", "bordes sobre la página"],
  ["--color-rio", "--color-borde", "barra de progreso sobre su pista"],
  ["--color-foco", "--color-fondo", "foco sobre la página"],
  ["--color-foco", "--color-superficie", "foco sobre tarjetas"],
  ["--color-foco", "--color-tinte-rio", "foco sobre la opción elegida"],
  ["--color-foco-sobre-oscuro", "--color-rio", "foco dentro de una cabecera río"],
  ["--color-foco-sobre-oscuro", "--color-texto", "foco dentro de una zona oscura"],
];

describe("tokens del Design System", () => {
  it("tienen la paleta de la ficha del prototipo", () => {
    const paleta = Object.fromEntries(
      [...TOKENS].filter(([nombre]) => nombre.startsWith("--color-") && !nombre.startsWith("--color-foco")),
    );

    expect(paleta).toEqual({
      "--color-rio": "#00796f",
      "--color-coral": "#ff6f61",
      "--color-naranja": "#ff7a45",
      "--color-texto": "#2d2d2d",
      "--color-texto-secundario": "#636363",
      "--color-control": "#8f8f8f",
      "--color-fondo": "#f7f7f7",
      "--color-superficie": "#ffffff",
      "--color-borde": "#e6e6e6",
      "--color-tinte-coral": "#ffe6e3",
      "--color-tinte-naranja": "#fff0e8",
      "--color-tinte-rio": "#e3f4f2",
    });
  });

  it.each(PARES_DE_TEXTO)("%s sobre %s cumple AA para texto (%s)", (texto, fondo) => {
    expect(contraste(color(texto), color(fondo))).toBeGreaterThanOrEqual(4.5);
  });

  it.each(PARES_SIN_TEXTO)("%s sobre %s llega a 3:1 (%s)", (elemento, fondo) => {
    expect(contraste(color(elemento), color(fondo))).toBeGreaterThanOrEqual(3);
  });

  it("no permite texto blanco sobre coral ni texto gris de controles", () => {
    expect(contraste(color("--color-superficie"), color("--color-coral"))).toBeLessThan(4.5);
    expect(contraste(color("--color-control"), color("--color-superficie"))).toBeLessThan(4.5);
  });

  it("sirve Poppins Regular y Bold desde la propia web", () => {
    const fuentes = [...CSS.matchAll(/font-weight:\s*(\d+);[^}]*?url\("([^"]+)"\)/g)].map(([, peso, ruta]) => ({
      peso,
      ruta: ruta!,
    }));

    expect(fuentes.map((f) => f.peso)).toEqual(["400", "700"]);
    for (const { ruta } of fuentes) {
      expect(ruta).toMatch(/^\.\/fuentes\/poppins-\d00-latin\.woff2$/);
      expect(existsSync(fileURLToPath(new URL(ruta, import.meta.url)))).toBe(true);
    }
    expect(CSS).not.toMatch(/https?:\/\//);
    expect(TOKENS.get("--fuente-base")).toMatch(/^"Poppins",/);
  });
});
