import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import NoEncontrada from "./not-found";

describe("página no encontrada (#38)", () => {
  it("explica en español que la página no existe y ofrece volver al inicio", () => {
    render(<NoEncontrada />);

    expect(screen.getByRole("main")).toBeInTheDocument();
    expect(screen.getByRole("heading", { level: 1, name: "No encontramos esta página" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Volver al inicio" })).toHaveAttribute("href", "/");
  });
});
