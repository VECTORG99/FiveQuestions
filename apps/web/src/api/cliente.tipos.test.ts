import { describe, expectTypeOf, it } from "vitest";

import type { ClienteDeApi } from "./cliente";
import type { Alergeno, ItinerarioSalida, Operaciones, PerfilEditadoSalida } from "./esquema";

/**
 * Pruebas de tipos de #33: las revisa `tsc` (npm run typecheck). Si el contrato cambia y el cliente no se adapta,
 * no compila.
 */

describe("tipos del cliente", () => {
  it("siguen al contrato", () => {
    expectTypeOf<ClienteDeApi["generarItinerario"]>().returns.resolves.toEqualTypeOf<ItinerarioSalida>();
    expectTypeOf<ClienteDeApi["editarRespuestas"]>().returns.resolves.toEqualTypeOf<PerfilEditadoSalida>();
    expectTypeOf<ItinerarioSalida["dias"][number]["items"][number]["pedir_sin"]>().toEqualTypeOf<Alergeno[]>();
    expectTypeOf<Operaciones["leer_itinerario"]["conToken"]>().toEqualTypeOf<true>();
  });

  it("exigen el token y respuestas válidas", () => {
    // @ts-expect-error: leer el perfil sin token no compila
    expectTypeOf<ClienteDeApi["leerPerfil"]>().toBeCallableWith("perfil");
    // @ts-expect-error: una alternativa que el contrato no tiene no compila
    expectTypeOf<ClienteDeApi["crearPerfil"]>().toBeCallableWith({ duracion: "7-dias" });
  });
});
