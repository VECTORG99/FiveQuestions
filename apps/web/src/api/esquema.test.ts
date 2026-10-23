// @vitest-environment node
import { readFileSync } from "node:fs";

import { describe, expect, it } from "vitest";

import { CONTRATO, ESQUEMA, generar } from "../../scripts/generar-api.mts";

/** Criterio de #33: el cliente generado está al día con docs/api/openapi.json. Corre en la CI con `npm test`. */

describe("esquema generado desde el contrato", () => {
  it("coincide con docs/api/openapi.json", () => {
    expect(readFileSync(ESQUEMA, "utf8")).toBe(generar(readFileSync(CONTRATO, "utf8")));
  });

  it("cambia si cambia el contrato", () => {
    const contrato = JSON.parse(readFileSync(CONTRATO, "utf8"));
    contrato.components.schemas.PerfilSalida.properties.version_nueva = { type: "integer" };

    expect(generar(JSON.stringify(contrato))).toContain("version_nueva?: number;");
  });

  it("falla ante un parámetro que no sea de ruta, en vez de ignorarlo", () => {
    const contrato = JSON.parse(readFileSync(CONTRATO, "utf8"));
    contrato.paths["/api/v1/cuestionario"].get.parameters = [
      { name: "largo", in: "query", schema: { type: "integer" } },
    ];

    expect(() => generar(JSON.stringify(contrato))).toThrow(/parámetros de query/);
  });

  it("exige duración y P1 a P5 en las entradas, aunque el contrato las declare con valor por defecto", () => {
    expect(generar(readFileSync(CONTRATO, "utf8"))).toContain("duracion: Duracion;");
    expect(generar(readFileSync(CONTRATO, "utf8"))).toContain("alergenos?: Alergeno[];");
  });

  it("falla ante una forma de esquema que no sabe traducir", () => {
    const contrato = JSON.parse(readFileSync(CONTRATO, "utf8"));
    contrato.components.schemas.PerfilSalida.properties.raro = { type: "tupla" };

    expect(() => generar(JSON.stringify(contrato))).toThrow(/esquema no soportado/);
  });
});
