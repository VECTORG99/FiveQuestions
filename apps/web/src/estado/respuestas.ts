/**
 * Respuestas del cuestionario mientras el turista las elige, y lo que hace falta para continuar en cada paso.
 * Son funciones puras: el estado vive en `ProveedorDeViaje`.
 */

import type { Alergeno, RespuestasEntrada, RespuestasSalida } from "@/api/esquema";

export const PASOS = ["duracion", "p1", "p2", "p3", "p4", "p5"] as const;
export type Paso = (typeof PASOS)[number];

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

export function responder(respuestas: Respuestas, paso: Paso, valor: string): Respuestas {
  if (paso !== "p4" || valor === respuestas.p4) return { ...respuestas, [paso]: valor };
  // Otra respuesta de salud: el consentimiento se vuelve a pedir, y los alérgenos solo siguen con alergia.
  return {
    ...respuestas,
    p4: valor as Respuestas["p4"],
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
  const { alergenos, ...valores } = guardadas;
  return {
    ...valores,
    alergenos,
    consentimiento_salud: guardadas.p4 !== PREFIERO_NO_DECIRLO,
  };
}
