import { describe, expect, it } from "vitest";

import { dias, enumerar, personas, pesos } from "./formato";

describe("formato", () => {
  it("escribe pesos chilenos con punto de miles", () => {
    expect(pesos(0)).toBe("$0");
    expect(pesos(1_200_000)).toBe("$1.200.000");
  });

  it("escribe días, personas y listas en español", () => {
    expect([dias(1), dias(3)]).toEqual(["1 día", "3 días"]);
    expect([personas("solo-yo"), personas("6-o-mas")]).toEqual(["1 persona", "6 o más personas"]);
    expect([enumerar(["Gluten"]), enumerar(["Gluten", "Leche", "Soya"])]).toEqual(["gluten", "gluten, leche y soya"]);
  });
});
