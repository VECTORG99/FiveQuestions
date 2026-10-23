import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { ETAPAS, Etapas } from "./Generando";

describe("etapas de la generación", () => {
  it("marcan hecho, en curso y pendiente, también para lectores de pantalla", () => {
    render(<Etapas actual={1} listo={false} />);

    expect(screen.getAllByRole("listitem").map((e) => e.textContent)).toEqual([
      `✓${ETAPAS[0]} (hecho)`,
      `${ETAPAS[1]} (en curso)`,
      `${ETAPAS[2]} (pendiente)`,
      `${ETAPAS[3]} (pendiente)`,
    ]);
  });

  it("al terminar quedan todas hechas", () => {
    render(<Etapas actual={1} listo />);

    expect(screen.getAllByText(/\(hecho\)/)).toHaveLength(4);
  });
});
