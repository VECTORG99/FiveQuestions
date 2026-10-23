import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import Inicio from "./page";

describe("página de inicio", () => {
  it("muestra la propuesta, lo que se va a preguntar y el botón Empezar, como en el prototipo", () => {
    render(<Inicio />);

    expect(screen.getByRole("main")).toBeInTheDocument();
    expect(
      screen.getByRole("heading", {
        level: 1,
        name: "Tu viaje a Valdivia en 5 preguntas",
      }),
    ).toBeInTheDocument();
    expect(screen.getByRole("heading", { level: 2, name: "Te vamos a preguntar" })).toBeInTheDocument();
    expect(screen.getAllByRole("listitem").map((item) => item.textContent)).toEqual([
      "1Cuántos viajan",
      "2Tu presupuesto",
      "3Qué quieren hacer",
      "4Cuidados de salud",
      "5El motivo del viaje",
    ]);
    expect(screen.getByRole("link", { name: "Empezar" })).toHaveAttribute("href", "/preguntas");
    expect(screen.getByText("No necesitas crear una cuenta.")).toBeInTheDocument();
  });
});
