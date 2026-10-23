import { randomBytes } from "node:crypto";

import { defineConfig, devices } from "@playwright/test";

// Clave de P4 solo para la API local de los e2e: es un dato de prueba, nunca un secreto del producto.
const CLAVE_DE_PRUEBA = randomBytes(32).toString("base64url");

/**
 * e2e (#36) contra el stack real: la web de Next en local y la api con PostgreSQL en `docker compose`
 * (infra/compose.e2e.yml). No hay mocks: las respuestas vienen de la API real con la semilla de ejemplo.
 */

const URL_DESARROLLO = "http://localhost:3001";
const baseURL = process.env.E2E_BASE_URL ?? URL_DESARROLLO;

export default defineConfig({
  testDir: "./e2e",
  outputDir: "e2e-resultados",
  fullyParallel: false,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 1 : 0,
  reporter: process.env.CI ? [["line"], ["html", { open: "never" }]] : "list",
  globalSetup: "./e2e/entorno.mts",
  globalTeardown: "./e2e/entorno.mts",
  use: {
    baseURL,
    locale: "es-CL",
    trace: "retain-on-failure",
    screenshot: "only-on-failure",
  },
  projects: [
    // Mismo motor en ambos: lo que mide #36 son los tamaños del prototipo, 390 y 1440 px.
    { name: "escritorio", use: { ...devices["Desktop Chrome"], viewport: { width: 1440, height: 900 } } },
    { name: "movil", use: { ...devices["Desktop Chrome"], viewport: { width: 390, height: 844 } } },
  ],
  webServer: [
    // En modo local la API la arranca Playwright; en Compose, ya corre el contenedor api.
    ...(process.env.E2E_MODO === "local"
      ? [
          {
            command: `${process.env.UV ?? "uv"} run uvicorn --factory fivequestions.main:create_app --port 8000`,
            cwd: "../api",
            url: "http://localhost:8000/health",
            reuseExistingServer: !process.env.CI,
            timeout: 120_000,
            env: {
              API_CORS_ORIGINS: "http://localhost:3001",
              DATABASE_URL: process.env.FQ_TEST_DATABASE_URL ?? "postgresql+psycopg://fq:fq-e2e@127.0.0.1:55432/fq",
              P4_ENCRYPTION_KEY: CLAVE_DE_PRUEBA,
            },
          },
        ]
      : []),
    {
      command: "npm run dev -- --port 3001",
      url: "http://localhost:3001",
      // En local se reutiliza un dev server que ya corra; en la CI siempre se parte uno nuevo.
      reuseExistingServer: !process.env.CI,
      timeout: 120_000,
      env: { NEXT_PUBLIC_API_URL: process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000" },
    },
  ],
});
