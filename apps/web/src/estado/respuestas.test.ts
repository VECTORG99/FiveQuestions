import { describe, expect, it } from "vitest";

import { desdeElPerfil, faltaEn, paraEnviar, primerPasoPendiente, responder, SIN_RESPUESTAS } from "./respuestas";

const COMPLETAS = {
  ...SIN_RESPUESTAS,
  duracion: "2-dias",
  p1: "dos-personas",
  p2: "150000-a-400000",
  p3: "naturaleza",
  p4: "ninguna",
  p5: "descansar",
  consentimiento_salud: true,
} as const;

describe("respuestas del cuestionario", () => {
  it("piden una opción en cada paso", () => {
    for (const paso of ["duracion", "p1", "p2", "p3", "p4", "p5"] as const) {
      expect(faltaEn({ ...COMPLETAS, [paso]: undefined }, paso)).toBe("Elige una opción para continuar");
    }
    expect(primerPasoPendiente(SIN_RESPUESTAS)).toBe("duracion");
    expect(primerPasoPendiente({ ...COMPLETAS })).toBeNull();
  });

  it("con alergia piden al menos un alimento y el consentimiento", () => {
    const conAlergia = responder({ ...COMPLETAS }, "p4", "alergia-alimentaria");

    expect(conAlergia.consentimiento_salud).toBe(false); // otra respuesta de salud: se vuelve a consentir
    expect(faltaEn(conAlergia, "p4")).toBe("Marca al menos un alimento para continuar");
    // Con alérgenos marcados pero sin consentir, el mensaje cambia y el botón sigue desactivado.
    expect(faltaEn({ ...conAlergia, alergenos: ["gluten"] }, "p4")).toBe(
      "Marca la casilla de consentimiento para continuar",
    );
    expect(faltaEn({ ...conAlergia, alergenos: ["gluten"] }, "p4")).toBe(
      "Marca la casilla de consentimiento para continuar",
    );
    expect(faltaEn({ ...conAlergia, alergenos: ["gluten"], consentimiento_salud: true }, "p4")).toBeNull();
  });

  it("con «Prefiero no decirlo» no piden consentimiento ni envían alérgenos", () => {
    const reservadas = responder(
      { ...COMPLETAS, p4: "alergia-alimentaria", alergenos: ["gluten"] },
      "p4",
      "prefiero-no-decirlo",
    );

    expect(faltaEn(reservadas, "p4")).toBeNull();
    expect(paraEnviar(reservadas)).toMatchObject({
      p4: "prefiero-no-decirlo",
      alergenos: [],
      consentimiento_salud: false,
    });
  });

  it("solo envían alérgenos con alergia alimentaria", () => {
    expect(paraEnviar({ ...COMPLETAS, alergenos: ["gluten"] }).alergenos).toEqual([]);
    expect(
      paraEnviar({
        ...COMPLETAS,
        p4: "alergia-alimentaria",
        alergenos: ["gluten"],
      }).alergenos,
    ).toEqual(["gluten"]);
  });

  it("al cargar el perfil guardado, el consentimiento ya se dio", () => {
    const guardadas = {
      duracion: "2-dias",
      p1: "solo-yo",
      p2: "hasta-150000",
      p3: "naturaleza",
      p4: "movilidad-reducida",
      p5: "aventura",
      alergenos: [],
    } as const;

    expect(desdeElPerfil({ ...guardadas, alergenos: [] })).toMatchObject({
      p4: "movilidad-reducida",
      consentimiento_salud: true,
    });
    expect(desdeElPerfil({ ...guardadas, p4: "prefiero-no-decirlo", alergenos: [] }).consentimiento_salud).toBe(false);
  });
});
