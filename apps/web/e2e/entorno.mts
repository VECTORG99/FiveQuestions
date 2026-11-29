import { spawnSync, type SpawnSyncReturns } from "node:child_process";
import { randomBytes } from "node:crypto";
import path from "node:path";
import { fileURLToPath } from "node:url";

/**
 * Deja api, base y semilla listas para los e2e (#36).
 *
 * - Por defecto, `docker compose` (o `podman compose`) con `infra/compose.e2e.yml`, como en la CI.
 * - Con `E2E_MODO=local`, levanta una base con `podman run` (o reutiliza una que ya corra) y arranca la API con
 *   `uv run uvicorn`, sin Docker. Sirve en máquinas sin Docker, con tal de tener Podman, y deja igual servicios
 *   reales: la web la parte Playwright.
 */

const RAIZ = fileURLToPath(new URL("../../..", import.meta.url)); // e2e/entorno.mts → raíz del repositorio
const API = path.join(RAIZ, "apps", "api");
const MODO_LOCAL = process.env.E2E_MODO === "local";
let CREADA_POR_NOSOTROS = false;
const UBICACION_UV = process.env.UV ?? "uv";
// Mismo criterio que playwright.config.mts: clave de prueba por corrida, nunca un secreto del producto.
const CLAVE_DE_PRUEBA = randomBytes(32).toString("base64url");

type Opciones = { cwd?: string; entorno?: Record<string, string | undefined> };

function ejecutar(orden: string, args: string[], opciones: Opciones = {}): string {
  // Los mensajes de las herramientas van a los logs de la prueba: si algo falla, se ve por qué.
  const r: SpawnSyncReturns<string> = spawnSync(orden, args, {
    cwd: opciones.cwd ?? RAIZ,
    encoding: "utf8",
    stdio: ["ignore", "pipe", "pipe"],
    env: opciones.entorno ? { ...process.env, ...opciones.entorno } : process.env,
  });
  if (r.status !== 0) {
    process.stdout.write(r.stdout ?? "");
    process.stderr.write(r.stderr ?? "");
    throw new Error(`falló: ${orden} ${args.join(" ")}`);
  }
  return r.stdout ?? "";
}

/** El Compose que encuentre, sin asumir Docker: el stack usa `docker compose` o `podman compose`. */
type Compose = { orden: string; args: string[] };

function compose(): Compose {
  const candidatos: Compose[] = [
    { orden: "docker", args: ["compose"] },
    { orden: "podman", args: ["compose"] },
    { orden: "podman-compose", args: [] },
  ];
  for (const candidato of candidatos) {
    const r = spawnSync(candidato.orden, [...candidato.args, "version"], { encoding: "utf8" });
    if (r.status === 0) return candidato;
  }
  throw new Error("No hay Docker Compose ni Podman Compose. Con E2E_MODO=local se usa solo Podman.");
}

function composeEjecutar(args: string[]): void {
  const { orden, args: base } = compose();
  // El override de e2e se pasa siempre: es el que deja la base accesible y aparta la web de Compose.
  ejecutar(orden, [...base, "-f", "compose.yaml", "-f", "infra/compose.e2e.yml", ...args]);
}

/** La base que levantamos la dejamos como estaba; la que ya corría, se reutiliza a propósito. */
export function globalTeardown(): void {
  if (MODO_LOCAL && CREADA_POR_NOSOTROS) {
    const r = spawnSync("podman", ["rm", "-f", "viajatu-e2e-pg"], { encoding: "utf8" });
    if (r.status !== 0) process.stdout.write(r.stderr ?? "");
  }
}

export default function globalSetup(): void {
  if (MODO_LOCAL) {
    // Si ya hay una base local (por ejemplo, la que usan las pruebas de la API), se reutiliza: el puerto y las
    // credenciales son las mismas que espera VT_TEST_DATABASE_URL.
    const enUso = spawnSync(
      "podman",
      ["ps", "--filter", "name=viajatu-e2e-pg", "--filter", "name=viajatu-pg-test", "--format", "{{.Names}}"],
      {
        encoding: "utf8",
      },
    ).stdout;
    CREADA_POR_NOSOTROS = !enUso.trim();
    if (CREADA_POR_NOSOTROS) {
      const base = ejecutar("podman", [
        "run",
        "-d",
        "--rm",
        "--name",
        "viajatu-e2e-pg",
        "-e",
        "POSTGRES_DB=viajatu",
        "-e",
        "POSTGRES_USER=viajatu",
        "-e",
        "POSTGRES_PASSWORD=viajatu-e2e",
        "-p",
        "127.0.0.1:55432:5432", // el huésped escucha en 55432; PostgreSQL, en 5432 dentro del contenedor
        "docker.io/library/postgres:17-alpine",
      ]).trim();
      console.log(`base e2e levantada (${base.slice(0, 12)})`);
    } else {
      console.log(`se reutiliza la base que ya corre: ${enUso.trim()}`);
    }
  } else {
    composeEjecutar(["up", "-d", "--build", "--wait", "--wait-timeout", "300"]);
    composeEjecutar([
      "exec",
      "-T",
      "api",
      "viajatu-catalogo",
      "cargar",
      "datos/catalogo_valdivia_ejemplo.json",
      "--ejemplo",
    ]);
    return;
  }

  // Modo local: la API y la base son locales. La URL de la base y la clave de P4 vienen del entorno, los mismos
  // que usan las pruebas de la API.
  const ambiente = {
    API_CORS_ORIGINS: "http://localhost:3001",
    DATABASE_URL: process.env.VT_TEST_DATABASE_URL ?? "postgresql+psycopg://viajatu:viajatu-e2e@127.0.0.1:55432/viajatu",
    P4_ENCRYPTION_KEY: CLAVE_DE_PRUEBA,
  };

  for (const args of [
    ["run", "alembic", "upgrade", "head"],
    [
      "run",
      "-m",
      "viajatu.catalogo.adaptadores.cli",
      "cargar",
      "datos/catalogo_valdivia_ejemplo.json",
      "--ejemplo",
    ],
  ]) {
    ejecutar(UBICACION_UV, args, { cwd: API, entorno: ambiente });
  }
}
