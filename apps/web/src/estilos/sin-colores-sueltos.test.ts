// @vitest-environment node
import { readdirSync, readFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

import { describe, expect, it } from "vitest";

/**
 * Criterio de #32: ningún componente usa colores fuera de los tokens de src/estilos/tokens.css, y la web no pide
 * recursos a terceros (Poppins se sirve desde la propia web).
 */

const SRC = fileURLToPath(new URL("..", import.meta.url));
const TOKENS = path.join(SRC, "estilos", "tokens.css");
const LAYOUT = path.join(SRC, "app", "layout.tsx");
const COLOR = /#(?:[0-9a-f]{8}|[0-9a-f]{6}|[0-9a-f]{3,4})\b|\b(?:rgba?|hsla?|hwb|lab|lch|oklab|oklch|color)\(/gi;

// Los 148 colores con nombre de CSS (CSS Color 4).
const NOMBRES = new Set([
  "aliceblue",
  "antiquewhite",
  "aqua",
  "aquamarine",
  "azure",
  "beige",
  "bisque",
  "black",
  "blanchedalmond",
  "blue",
  "blueviolet",
  "brown",
  "burlywood",
  "cadetblue",
  "chartreuse",
  "chocolate",
  "coral",
  "cornflowerblue",
  "cornsilk",
  "crimson",
  "cyan",
  "darkblue",
  "darkcyan",
  "darkgoldenrod",
  "darkgray",
  "darkgreen",
  "darkgrey",
  "darkkhaki",
  "darkmagenta",
  "darkolivegreen",
  "darkorange",
  "darkorchid",
  "darkred",
  "darksalmon",
  "darkseagreen",
  "darkslateblue",
  "darkslategray",
  "darkslategrey",
  "darkturquoise",
  "darkviolet",
  "deeppink",
  "deepskyblue",
  "dimgray",
  "dimgrey",
  "dodgerblue",
  "firebrick",
  "floralwhite",
  "forestgreen",
  "fuchsia",
  "gainsboro",
  "ghostwhite",
  "gold",
  "goldenrod",
  "gray",
  "green",
  "greenyellow",
  "grey",
  "honeydew",
  "hotpink",
  "indianred",
  "indigo",
  "ivory",
  "khaki",
  "lavender",
  "lavenderblush",
  "lawngreen",
  "lemonchiffon",
  "lightblue",
  "lightcoral",
  "lightcyan",
  "lightgoldenrodyellow",
  "lightgray",
  "lightgreen",
  "lightgrey",
  "lightpink",
  "lightsalmon",
  "lightseagreen",
  "lightskyblue",
  "lightslategray",
  "lightslategrey",
  "lightsteelblue",
  "lightyellow",
  "lime",
  "limegreen",
  "linen",
  "magenta",
  "maroon",
  "mediumaquamarine",
  "mediumblue",
  "mediumorchid",
  "mediumpurple",
  "mediumseagreen",
  "mediumslateblue",
  "mediumspringgreen",
  "mediumturquoise",
  "mediumvioletred",
  "midnightblue",
  "mintcream",
  "mistyrose",
  "moccasin",
  "navajowhite",
  "navy",
  "oldlace",
  "olive",
  "olivedrab",
  "orange",
  "orangered",
  "orchid",
  "palegoldenrod",
  "palegreen",
  "paleturquoise",
  "palevioletred",
  "papayawhip",
  "peachpuff",
  "peru",
  "pink",
  "plum",
  "powderblue",
  "purple",
  "rebeccapurple",
  "red",
  "rosybrown",
  "royalblue",
  "saddlebrown",
  "salmon",
  "sandybrown",
  "seagreen",
  "seashell",
  "sienna",
  "silver",
  "skyblue",
  "slateblue",
  "slategray",
  "slategrey",
  "snow",
  "springgreen",
  "steelblue",
  "tan",
  "teal",
  "thistle",
  "tomato",
  "turquoise",
  "violet",
  "wheat",
  "white",
  "whitesmoke",
  "yellow",
  "yellowgreen",
]);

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

/** Colores con nombre: en CSS, como palabra de un valor; en TS y TSX, como cadena completa («"white"»). */
export function coloresConNombre(codigo: string, esCss: boolean): string[] {
  if (esCss) {
    const valores = [...codigo.replace(/var\(--[\w-]+\)/g, "").matchAll(/[\w-]+\s*:\s*([^;{}]+)/g)].map((m) => m[1]!);
    return valores.flatMap((valor) => (valor.match(/[a-z]+/gi) ?? []).filter((p) => NOMBRES.has(p.toLowerCase())));
  }
  return [...codigo.matchAll(/["'`]([a-z]+)["'`]/gi)].map((m) => m[1]!).filter((p) => NOMBRES.has(p.toLowerCase()));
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
        const encontrados = [...codigo.matchAll(COLOR)].map(([texto]) => texto);
        return [...encontrados, ...coloresConNombre(codigo, ruta.endsWith(".css"))].map((texto) => ({
          ruta: path.relative(SRC, ruta),
          texto,
        }));
      })
      // themeColor va en los metadatos, que no leen variables CSS: solo puede ser el río.
      .filter(({ ruta, texto }) => !(path.join(SRC, ruta) === LAYOUT && texto.toLowerCase() === colorDelRio()));

    expect(sueltos).toEqual([]);
  });

  it("detecta colores con nombre en CSS y en componentes", () => {
    expect(coloresConNombre(".a { color: white; border: 1px solid LightCoral; }", true)).toEqual([
      "white",
      "LightCoral",
    ]);
    expect(coloresConNombre("<p style={{ color: \"white\", borderColor: 'black' }} />", false)).toEqual([
      "white",
      "black",
    ]);
    expect(coloresConNombre(".a { background: var(--color-coral); font-family: system-ui; }", true)).toEqual([]);
    expect(coloresConNombre('const red = "Revisa tu conexión a la red";', false)).toEqual([]);
  });
});

describe("recursos de terceros", () => {
  it("ningún archivo pide fuentes ni estilos a otro dominio", () => {
    const externos = archivos(SRC).flatMap((ruta) => {
      const codigo = readFileSync(ruta, "utf8");
      const css = ruta.endsWith(".css") ? [...codigo.matchAll(/url\(\s*["']?(https?:)?\/\//g)] : [];
      const fuentes = [...codigo.matchAll(/next\/font\/google|fonts\.(googleapis|gstatic)\.com/g)];
      return [...css, ...fuentes].map(([texto]) => `${path.relative(SRC, ruta)}: ${texto}`);
    });

    expect(externos).toEqual([]);
  });
});
