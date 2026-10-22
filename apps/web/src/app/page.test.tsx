import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import Inicio from "./page";

describe("página de inicio", () => {
  it("muestra el título y la propuesta en una región principal", () => {
    render(<Inicio />);

    expect(screen.getByRole("main")).toBeInTheDocument();
    expect(screen.getByRole("heading", { level: 1, name: "FiveQuestions" })).toBeInTheDocument();
    expect(screen.getByText("Tu itinerario por Valdivia en cinco preguntas.")).toBeInTheDocument();
  });
});
