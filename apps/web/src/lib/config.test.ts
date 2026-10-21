import { describe, expect, it } from "vitest";

import { urlApi } from "./config";

describe("urlApi", () => {
  it("usa NEXT_PUBLIC_API_URL sin la barra final", () => {
    expect(urlApi("http://localhost:8000/")).toBe("http://localhost:8000");
    expect(urlApi(" https://api.fq.example ")).toBe("https://api.fq.example");
  });

  it("falla con un mensaje claro si falta", () => {
    expect(() => urlApi(undefined)).toThrow(/Falta NEXT_PUBLIC_API_URL/);
    expect(() => urlApi("  ")).toThrow(/Falta NEXT_PUBLIC_API_URL/);
  });

  it("rechaza URL sin esquema http o https", () => {
    expect(() => urlApi("localhost:8000")).toThrow(/debe empezar con http/);
  });
});
