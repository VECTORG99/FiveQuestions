import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { AvisoDeError } from "./Estado";

describe("aviso de error (#38)", () => {
  it("muestra el mensaje y el código para soporte cuando lo hay", () => {
    render(<AvisoDeError mensaje="Tuvimos un problema inesperado." codigoDeSoporte="4b2da473" />);

    const aviso = screen.getByRole("alert");
    expect(aviso).toHaveTextContent("Tuvimos un problema inesperado.");
    expect(aviso).toHaveTextContent("Si el problema sigue, comparte este código con soporte: 4b2da473");
  });

  it("sin código, no lo menciona; con «Reintentar», lo ofrece", () => {
    const reintentar = vi.fn();
    render(<AvisoDeError mensaje="No encontramos ese itinerario." codigoDeSoporte={null} onReintentar={reintentar} />);

    expect(screen.getByRole("alert")).not.toHaveTextContent("soporte");
    fireEvent.click(screen.getByRole("button", { name: "Reintentar" }));
    expect(reintentar).toHaveBeenCalledOnce();
  });
});
