import { render, screen } from "@testing-library/react";
import { existsSync, readFileSync } from "node:fs";
import path from "node:path";
import { describe, expect, it } from "vitest";

import { Logo } from "./Logo";

/** Criterios de #97: la marca se lee «ViajaTú», el dibujo es decorativo y el favicon usa solo colores de los tokens. */

const SRC = path.resolve("src"); // vitest corre desde apps/web; en jsdom, import.meta.url no es un archivo
const APP = path.join(SRC, "app");

function coloresDeTokens(): Set<string> {
  const tokens = readFileSync(path.join(SRC, "estilos", "tokens.css"), "utf8");
  return new Set([...tokens.matchAll(/#[0-9a-f]{6}\b/gi)].map(([c]) => c.toLowerCase()));
}

describe("logo de ViajaTú", () => {
  it("se lee como «ViajaTú» y el pin es decorativo", () => {
    const { container } = render(<Logo />);

    expect(screen.getByText((_, nodo) => nodo?.tagName === "P" && nodo.textContent === "ViajaTú")).toBeInTheDocument();
    const dibujo = container.querySelector("svg");
    expect(dibujo).toHaveAttribute("aria-hidden", "true");
    expect(dibujo).toHaveAttribute("focusable", "false");
  });

  it("dibuja con las variables de los tokens, no con colores sueltos", () => {
    const { container } = render(<Logo />);

    const rellenos = [...container.querySelectorAll("svg [fill], svg [stroke]")].flatMap((n) =>
      [n.getAttribute("fill"), n.getAttribute("stroke")].filter((v): v is string => !!v && v !== "none"),
    );
    expect(rellenos.length).toBeGreaterThan(0);
    for (const valor of rellenos) expect(valor).toMatch(/^var\(--color-[a-z-]+\)$/);
  });
});

describe("favicon", () => {
  it("existen el ícono SVG, el .ico y el ícono de Apple", () => {
    for (const archivo of ["icon.svg", "favicon.ico", "apple-icon.png"]) {
      expect(existsSync(path.join(APP, archivo)), archivo).toBe(true);
    }
  });

  it("el ícono SVG solo usa colores de tokens.css", () => {
    const svg = readFileSync(path.join(APP, "icon.svg"), "utf8");
    const usados = [...svg.matchAll(/#[0-9a-f]{3,8}\b/gi)].map(([c]) => c.toLowerCase());
    const permitidos = coloresDeTokens();

    expect(usados.length).toBeGreaterThan(0);
    for (const color of usados) expect(permitidos.has(color), color).toBe(true);
  });
});
