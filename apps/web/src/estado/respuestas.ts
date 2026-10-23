/**
 * Respuestas del cuestionario mientras el turista las elige, y lo que hace falta para continuar en cada paso.
 * Son funciones puras: el estado vive en `ProveedorDeViaje`.
 */

import type { Alergeno, RespuestasEntrada, RespuestasSalida } from "@/api/esquema";

export const PASOS = ["duracion", "p1", "p2", "p3", "p4", "p5"] as const;
export type Paso = (typeof PASOS)[number];

/** Los alérgenos que el cuestionario ofrece (RN-5Q-05); los demás ids no se envían a la API. */
export const ALERGENOS = [
  "gluten",
  "crustaceos-y-mariscos",
  "huevo",
  "pescado",
  "mani",
  "soya",
  "leche",
  "frutos-secos",
  "sulfitos",
] as const;

export const ALERGIA = "alergia-alimentaria";
export const PREFIERO_NO_DECIRLO = "prefiero-no-decirlo";

type Valores = { [K in Paso]?: NonNullable<RespuestasEntrada[K]> };

export type Respuestas = Valores & {
  alergenos: Alergeno[];
  consentimiento_salud: boolean;
};

export const SIN_RESPUESTAS: Respuestas = {
  alergenos: [],
  consentimiento_salud: false,
};

export function esPaso(valor: string | null | undefined): valor is Paso {
  return (PASOS as readonly string[]).includes(valor ?? "");
}

/** Alternativas conocidas por paso, las mismas del vocabulario de la API. */
const VALORES: Record<Paso, readonly string[]> = {
  duracion: ["1-dia", "2-dias", "3-dias", "4-dias", "5-o-mas-dias"],
  p1: ["solo-yo", "dos-personas", "de-3-a-5", "6-o-mas"],
  p2: ["hasta-150000", "150000-a-400000", "400000-a-800000", "mas-de-800000"],
  p3: ["naturaleza", "rio-y-navegacion", "historia-y-cultura", "comida-y-cerveza"],
  p4: ["ninguna", "movilidad-reducida", "evitar-esfuerzo-intenso", "alergia-alimentaria", "prefiero-no-decirlo"],
  p5: ["descansar", "aventura", "familia-con-ninos", "escapada-en-pareja", "trabajo-y-tiempo-libre"],
};

export function esValorDe(paso: Paso, valor: string): boolean {
  return VALORES[paso].includes(valor);
}

export function responder(respuestas: Respuestas, paso: Paso, valor: string): Respuestas {
  if (!esValorDe(paso, valor)) throw new Error(`«${valor}» no es una alternativa de ${paso}`);
  if (paso !== "p4" || valor === respuestas.p4) return { ...respuestas, [paso]: valor };
  // Otra respuesta de salud: el consentimiento se vuelve a pedir, y los alérgenos solo siguen con alergia.
  return {
    ...respuestas,
    p4: valor as NonNullable<Respuestas["p4"]>, // ya pasó esValorDe
    alergenos: [],
    consentimiento_salud: false,
  };
}

export function requiereConsentimiento(respuestas: Respuestas): boolean {
  return respuestas.p4 !== undefined && respuestas.p4 !== PREFIERO_NO_DECIRLO;
}

/** Qué falta para continuar en el paso, o `null` si se puede seguir. */
export function faltaEn(respuestas: Respuestas, paso: Paso): string | null {
  if (respuestas[paso] === undefined) return "Elige una opción para continuar";
  if (paso !== "p4") return null;
  if (respuestas.p4 === ALERGIA && respuestas.alergenos.length === 0) {
    return "Marca al menos un alimento para continuar";
  }
  if (requiereConsentimiento(respuestas) && !respuestas.consentimiento_salud) {
    return "Marca la casilla de consentimiento para continuar";
  }
  return null;
}

export function primerPasoPendiente(respuestas: Respuestas): Paso | null {
  return PASOS.find((paso) => faltaEn(respuestas, paso) !== null) ?? null;
}

export function paraEnviar(respuestas: Respuestas): RespuestasEntrada {
  const { alergenos, consentimiento_salud, ...valores } = respuestas;
  return {
    ...valores,
    alergenos: respuestas.p4 === ALERGIA ? alergenos : [],
    consentimiento_salud: requiereConsentimiento(respuestas) && consentimiento_salud,
  };
}

/** Las respuestas guardadas del perfil. Ya se consintió al guardarlas, salvo con «Prefiero no decirlo». */
export function desdeElPerfil(guardadas: RespuestasSalida): Respuestas {
  const { alergenos, p4, ...valores } = guardadas;
  return {
    ...valores,
    p4,
    alergenos,
    // Sin respuesta de salud no hay consentimiento que deducir.
    consentimiento_salud: p4 !== undefined && p4 !== PREFIERO_NO_DECIRLO,
  };
}
