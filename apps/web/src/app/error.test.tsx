import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import ErrorDePagina from "./error";

describe("página de error (#38)", () => {
  it("explica en español, sin el detalle técnico, y permite reintentar o volver al inicio", () => {
    const retry = vi.fn();
    render(<ErrorDePagina error={new Error("TypeError: cannot read properties of undefined")} retry={retry} />);

    // La pantalla cambió sin navegar: el foco va al título para que un lector de pantalla anuncie el fallo.
    expect(screen.getByRole("heading", { level: 1, name: "Algo salió mal" })).toHaveFocus();
    expect(screen.getByRole("main")).not.toHaveTextContent("TypeError");
    fireEvent.click(screen.getByRole("button", { name: "Reintentar" }));
    expect(retry).toHaveBeenCalledOnce();
    expect(screen.getByRole("link", { name: "Volver al inicio" })).toHaveAttribute("href", "/");
  });

  it("si el error viene del servidor, muestra su identificador como código para soporte", () => {
    const error = Object.assign(new Error("An error occurred in the Server Components render."), { digest: "123456789" });
    render(<ErrorDePagina error={error} retry={() => {}} />);

    expect(screen.getByRole("main")).toHaveTextContent("Si el problema sigue, comparte este código con soporte: 123456789");
  });
});
