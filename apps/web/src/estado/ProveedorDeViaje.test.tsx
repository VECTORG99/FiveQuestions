import { act, render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it } from "vitest";

import { ProveedorDeViaje, useViaje } from "./ProveedorDeViaje";
import { SIN_RESPUESTAS } from "./respuestas";

function Boton() {
  const viaje = useViaje();
  return (
    <button
      type="button"
      onClick={() => {
        viaje.reemplazarRespuestas({ ...SIN_RESPUESTAS, p4: "alergia-alimentaria", alergenos: ["gluten"] });
        viaje.guardarSesion({ perfilId: "p-1", token: "secreto", itinerarioId: "i-1" });
      }}
    >
      guardar
    </button>
  );
}

describe("proveedor de viaje", () => {
  beforeEach(() => window.sessionStorage.clear());

  it("no guarda las respuestas ni datos de salud en el dispositivo", () => {
    render(
      <ProveedorDeViaje>
        <Boton />
      </ProveedorDeViaje>,
    );

    act(() => screen.getByRole("button", { name: "guardar" }).click());

    expect(Object.keys(window.sessionStorage)).toEqual(["fivequestions.sesion"]);
    const guardado = window.sessionStorage.getItem("fivequestions.sesion") ?? "";
    expect(guardado).toBe(JSON.stringify({ perfilId: "p-1", token: "secreto", itinerarioId: "i-1" }));
    expect(guardado).not.toContain("alergia");
    expect(guardado).not.toContain("gluten");
  });
});
