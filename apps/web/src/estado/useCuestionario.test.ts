// @vitest-environment node
import { describe, expect, it } from "vitest";

import { ErrorDeApi, MENSAJE_GENERICO } from "@/api/cliente";

import { problemaDe } from "./useCuestionario";

describe("problema que ve el turista (#38)", () => {
  it("si falló el servidor, ofrece el identificador de la solicitud como código para soporte", () => {
    const error = new ErrorDeApi(500, "error_interno", "Tuvimos un problema inesperado.", [], "4b2da473");

    expect(problemaDe(error)).toEqual({ mensaje: "Tuvimos un problema inesperado.", codigoDeSoporte: "4b2da473" });
  });

  it("si el turista puede corregirlo (4xx), muestra solo el mensaje", () => {
    const error = new ErrorDeApi(404, "itinerario_no_encontrado", "No encontramos ese itinerario.", [], "abc");

    expect(problemaDe(error)).toEqual({ mensaje: "No encontramos ese itinerario.", codigoDeSoporte: null });
  });

  it("un error que no viene de la API usa el mensaje genérico, sin código", () => {
    expect(problemaDe(new TypeError("x is undefined"))).toEqual({ mensaje: MENSAJE_GENERICO, codigoDeSoporte: null });
  });
});
