import { afterEach, describe, expect, it, vi } from "vitest";

import { urlApi } from "./config";

afterEach(() => {
  vi.unstubAllEnvs();
});

describe("urlApi", () => {
  it("lee NEXT_PUBLIC_API_URL del entorno y quita la barra final", () => {
    vi.stubEnv("NEXT_PUBLIC_API_URL", "http://localhost:8000/");
    expect(urlApi()).toBe("http://localhost:8000");
  });

  it("acepta https y recorta espacios", () => {
    expect(urlApi(" https://api.viajatu.example ")).toBe("https://api.viajatu.example");
  });

  it("falla con un mensaje claro si la variable falta o está vacía", () => {
    vi.stubEnv("NEXT_PUBLIC_API_URL", "");
    expect(() => urlApi()).toThrow(/Falta NEXT_PUBLIC_API_URL/);
    expect(() => urlApi("  ")).toThrow(/Falta NEXT_PUBLIC_API_URL/);
  });

  it("rechaza valores que no son una URL http(s) con servidor", () => {
    expect(() => urlApi("localhost:8000")).toThrow(/debe empezar con http/);
    expect(() => urlApi("ftp://viajatu.example")).toThrow(/debe empezar con http/);
    expect(() => urlApi("http://")).toThrow(/no es una URL válida/);
  });
});
