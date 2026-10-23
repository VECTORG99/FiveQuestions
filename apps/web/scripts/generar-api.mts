/**
 * Genera `src/api/esquema.ts` desde el contrato publicado en `docs/api/openapi.json` (#33).
 *
 *   node scripts/generar-api.mts              escribe el archivo
 *   node scripts/generar-api.mts --verificar  falla si el archivo no coincide con el contrato
 *
 * Sin dependencias: el contrato que genera FastAPI usa un subconjunto chico de JSON Schema (objetos, enums,
 * listas, `$ref`, `anyOf` con `null` y `const`). Ante cualquier otra forma, falla en vez de adivinar.
 */

import { readFileSync, writeFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

type Esquema = {
  $ref?: string;
  type?: string;
  enum?: unknown[];
  const?: unknown;
  anyOf?: Esquema[];
  items?: Esquema;
  properties?: Record<string, Esquema>;
  required?: string[];
  additionalProperties?: boolean | Esquema;
  description?: string;
};

type Operacion = {
  operationId?: string;
  summary?: string;
  parameters?: { name: string; in: string; schema: Esquema }[];
  requestBody?: { content: Record<string, { schema: Esquema }> };
  responses: Record<string, { content?: Record<string, { schema: Esquema }> }>;
  security?: unknown[];
};

type Contrato = {
  info: { title: string; version: string };
  paths: Record<string, Record<string, Operacion>>;
  components: { schemas: Record<string, Esquema> };
};

export const CONTRATO = fileURLToPath(new URL("../../../docs/api/openapi.json", import.meta.url));
export const ESQUEMA = fileURLToPath(new URL("../src/api/esquema.ts", import.meta.url));

const METODOS = ["get", "post", "put", "patch", "delete"];

function documentar(texto: string | undefined, sangria: string): string {
  if (!texto) return "";
  const linea = texto.replace(/\s+/g, " ").trim().replace(/\*\//g, "*\\/");
  return `${sangria}/** ${linea} */\n`;
}

function nombreDe(ref: string): string {
  const nombre = /^#\/components\/schemas\/(\w+)$/.exec(ref)?.[1];
  if (!nombre) throw new Error(`$ref no soportado: ${ref}`);
  return nombre;
}

function clave(nombre: string): string {
  return /^[A-Za-z_$][\w$]*$/.test(nombre) ? nombre : JSON.stringify(nombre);
}

function tipo(esquema: Esquema, sangria: string): string {
  if (esquema.$ref) return nombreDe(esquema.$ref);
  if (esquema.const !== undefined) return JSON.stringify(esquema.const);
  if (esquema.enum) return esquema.enum.map((v) => JSON.stringify(v)).join(" | ");
  if (esquema.anyOf) return esquema.anyOf.map((s) => tipo(s, sangria)).join(" | ");
  switch (esquema.type) {
    case "string":
      return "string";
    case "integer":
    case "number":
      return "number";
    case "boolean":
      return "boolean";
    case "null":
      return "null";
    case "array": {
      if (!esquema.items) throw new Error("lista sin items");
      const elemento = tipo(esquema.items, sangria);
      return elemento.includes(" | ") ? `(${elemento})[]` : `${elemento}[]`;
    }
    case "object": {
      if (esquema.properties) return objeto(esquema, sangria);
      if (esquema.additionalProperties && typeof esquema.additionalProperties === "object") {
        return `Record<string, ${tipo(esquema.additionalProperties, sangria)}>`;
      }
      return "Record<string, unknown>";
    }
    default:
      throw new Error(`esquema no soportado: ${JSON.stringify(esquema)}`);
  }
}

function objeto(esquema: Esquema, sangria: string): string {
  const requeridos = new Set(esquema.required ?? []);
  const interior = `${sangria}  `;
  const campos = Object.entries(esquema.properties ?? {}).map(
    ([nombre, campo]) =>
      `${documentar(campo.description, interior)}${interior}${clave(nombre)}${requeridos.has(nombre) ? "" : "?"}: ${tipo(campo, interior)};\n`,
  );
  return `{\n${campos.join("")}${sangria}}`;
}

function declaracion(nombre: string, esquema: Esquema): string {
  const doc = documentar(esquema.description, "");
  if (esquema.type === "object" && esquema.properties)
    return `${doc}export interface ${nombre} ${objeto(esquema, "")}\n`;
  return `${doc}export type ${nombre} = ${tipo(esquema, "")};\n`;
}

function esquemaJson(contenido: Record<string, { schema: Esquema }> | undefined): Esquema | undefined {
  return contenido?.["application/json"]?.schema;
}

function operaciones(contrato: Contrato): string {
  const tipos: string[] = [];
  const valores: string[] = [];
  const rutas = Object.keys(contrato.paths).sort();
  for (const ruta of rutas) {
    for (const metodo of METODOS) {
      const op = contrato.paths[ruta]?.[metodo];
      if (!op) continue;
      if (!op.operationId) throw new Error(`${metodo.toUpperCase()} ${ruta} no tiene operationId`);
      const exitos = Object.keys(op.responses)
        .filter((estado) => /^2\d\d$/.test(estado))
        .sort();
      const estado = exitos[0];
      if (!estado) throw new Error(`${op.operationId} no declara una respuesta exitosa`);
      const respuesta = esquemaJson(op.responses[estado]?.content);
      const cuerpo = esquemaJson(op.requestBody?.content);
      const recibidos = op.parameters ?? [];
      const noEnRuta = recibidos.filter((p) => p.in !== "path");
      if (noEnRuta.length) {
        // El cliente no sabe armarlos todavía: mejor fallar aquí que dejar un filtro sin aplicar.
        throw new Error(`${op.operationId} tiene parámetros de ${noEnRuta.map((p) => p.in).join(" y ")}`);
      }
      const enRuta = recibidos;
      const parametros = enRuta.length
        ? `{ ${enRuta.map((p) => `${clave(p.name)}: ${tipo(p.schema, "    ")}`).join("; ")} }`
        : "Record<string, never>";
      const conToken = Boolean(op.security?.length);
      tipos.push(
        `${documentar(op.summary, "  ")}  ${op.operationId}: {\n` +
          `    metodo: "${metodo.toUpperCase()}";\n` +
          `    ruta: "${ruta}";\n` +
          `    parametros: ${parametros};\n` +
          `    cuerpo: ${cuerpo ? tipo(cuerpo, "    ") : "undefined"};\n` +
          `    respuesta: ${respuesta ? tipo(respuesta, "    ") : "undefined"};\n` +
          `    conToken: ${conToken};\n` +
          `    estado: ${JSON.stringify(estado)};\n` +
          `  };\n`,
      );
      valores.push(
        `  ${op.operationId}: { metodo: "${metodo.toUpperCase()}", ruta: "${ruta}", estado: ${JSON.stringify(estado)}, conToken: ${conToken} },\n`,
      );
    }
  }
  return (
    `/** Cada operación del contrato: método, ruta, parámetros de ruta, cuerpo, respuesta exitosa y si pide token. */\n` +
    `export interface Operaciones {\n${tipos.join("")}}\n\n` +
    `type ValorDeOperaciones = { [K in keyof Operaciones]: {\n` +
    `  metodo: Operaciones[K]["metodo"];\n` +
    `  ruta: Operaciones[K]["ruta"];\n` +
    `  estado: Operaciones[K]["estado"];\n` +
    `  conToken: Operaciones[K]["conToken"];\n` +
    `} };\n\n` +
    // `satisfies` ata las dos mitades: si una operación cambia en una y no en la otra, no compila.
    `export const OPERACIONES = {\n${valores.join("")}} satisfies ValorDeOperaciones;\n`
  );
}

export function generar(textoDelContrato: string): string {
  const contrato = JSON.parse(textoDelContrato) as Contrato;
  const nombres = Object.keys(contrato.components.schemas).sort();
  const declaraciones = nombres.map((n) => declaracion(n, contrato.components.schemas[n]!));
  return (
    `/*\n` +
    ` * Generado por scripts/generar-api.mts desde docs/api/openapi.json (${contrato.info.title} ${contrato.info.version}).\n` +
    ` * No se edita a mano: después de cambiar el contrato, corre «npm run api:generar».\n` +
    ` */\n\n` +
    `${declaraciones.join("\n")}\n${operaciones(contrato)}`
  );
}

function principal(argumentos: string[]): void {
  const generado = generar(readFileSync(CONTRATO, "utf8"));
  if (argumentos.includes("--verificar")) {
    let actual = "";
    try {
      actual = readFileSync(ESQUEMA, "utf8");
    } catch {
      // sin archivo: queda desactualizado
    }
    if (actual !== generado) {
      console.error("src/api/esquema.ts no coincide con docs/api/openapi.json: corre «npm run api:generar».");
      process.exit(1);
    }
    return;
  }
  writeFileSync(ESQUEMA, generado);
}

if (process.argv[1] && fileURLToPath(import.meta.url) === process.argv[1]) {
  principal(process.argv.slice(2));
}
