// @vitest-environment node
import { readdirSync, readFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

import { describe, expect, it } from "vitest";

/** Criterio de #32: ningún componente usa colores fuera de los tokens de src/estilos/tokens.css. */

const SRC = fileURLToPath(new URL("..", import.meta.url));
const TOKENS = path.join(SRC, "estilos", "tokens.css");
const LAYOUT = path.join(SRC, "app", "layout.tsx");
const COLOR = /#(?:[0-9a-f]{8}|[0-9a-f]{6}|[0-9a-f]{3,4})\b|\b(?:rgba?|hsla?|hwb|lab|lch|oklab|oklch)\(/gi;
const COLOR_CON_NOMBRE = /:[^;{}]*\b(?:white|black|red|green|blue|gr[ae]y|orange|coral|teal|tomato|silver)\b/gi;

function archivos(directorio: string): string[] {
  return readdirSync(directorio, { withFileTypes: true }).flatMap((entrada) => {
    const ruta = path.join(directorio, entrada.name);
    if (entrada.isDirectory()) return archivos(ruta);
    return /\.(css|ts|tsx|mts)$/.test(entrada.name) && !/\.test\.tsx?$/.test(entrada.name) ? [ruta] : [];
  });
}

function sinComentarios(codigo: string): string {
  return codigo.replace(/\/\*[\s\S]*?\*\//g, "").replace(/(^|[^:])\/\/.*$/gm, "$1");
}

function colorDelRio(): string {
  return /--color-rio:\s*(#[0-9a-f]{6});/i.exec(readFileSync(TOKENS, "utf8"))![1]!.toLowerCase();
}

describe("colores", () => {
  it("solo aparecen como literales en tokens.css", () => {
    const sueltos = archivos(SRC)
      .filter((ruta) => ruta !== TOKENS)
      .flatMap((ruta) => {
        const codigo = sinComentarios(readFileSync(ruta, "utf8"));
        const conNombre = ruta.endsWith(".css")
          ? [...codigo.replace(/var\(--[\w-]+\)/g, "").matchAll(COLOR_CON_NOMBRE)]
          : [];
        return [...codigo.matchAll(COLOR), ...conNombre].map(([texto]) => ({ ruta: path.relative(SRC, ruta), texto }));
      })
      // themeColor va en los metadatos, que no leen variables CSS: solo puede ser el río.
      .filter(({ ruta, texto }) => !(path.join(SRC, ruta) === LAYOUT && texto.toLowerCase() === colorDelRio()));

    expect(sueltos).toEqual([]);
  });
});
