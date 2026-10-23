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

  it("falla ante una forma de esquema que no sabe traducir", () => {
    const contrato = JSON.parse(readFileSync(CONTRATO, "utf8"));
    contrato.components.schemas.PerfilSalida.properties.raro = { type: "tupla" };

    expect(() => generar(JSON.stringify(contrato))).toThrow(/esquema no soportado/);
  });
});
