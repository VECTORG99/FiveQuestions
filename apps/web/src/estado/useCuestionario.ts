"use client";

import { useEffect, useState } from "react";

import { ErrorDeApi, MENSAJE_GENERICO } from "@/api/cliente";
import type { PreguntaSalida } from "@/api/esquema";

import { useViaje } from "./ProveedorDeViaje";

export function mensajeDe(error: unknown): string {
  return error instanceof ErrorDeApi ? error.message : MENSAJE_GENERICO;
}

/** Lo que ve el turista ante un error (#38): el mensaje y, si falló el servidor, un código para soporte (ERR-02). */
export type Problema = { mensaje: string; codigoDeSoporte: string | null };

export function problemaDe(error: unknown): Problema {
  // Un 4xx lo resuelve el turista con el mensaje; un 5xx es nuestro, y el código ayuda a encontrarlo en los logs.
  const codigoDeSoporte = error instanceof ErrorDeApi && error.estado >= 500 ? error.idSolicitud : null;
  return { mensaje: mensajeDe(error), codigoDeSoporte };
}

/** Las preguntas de `GET /api/v1/cuestionario`, con su error y una forma de reintentar. */
export function useCuestionario() {
  const { api } = useViaje();
  const [preguntas, setPreguntas] = useState<PreguntaSalida[] | null>(null);
  const [error, setError] = useState<Problema | null>(null);
  const [intento, setIntento] = useState(0);

  useEffect(() => {
    let vigente = true;
    api()
      .cuestionario()
      .then((cuestionario) => vigente && setPreguntas(cuestionario.preguntas))
      .catch((e: unknown) => vigente && setError(problemaDe(e)));
    return () => {
      vigente = false;
    };
  }, [api, intento]);

  function reintentar() {
    setError(null);
    setIntento((n) => n + 1);
  }

  return { preguntas, error, reintentar };
}

/** El texto que ve el turista para una alternativa (o un alérgeno) de una pregunta. */
export function textosDe(preguntas: readonly PreguntaSalida[], id: string): Map<string, string> {
  const pregunta = preguntas.find((p) => p.id === id);
  const textos = new Map<string, string>();
  for (const alternativa of pregunta?.alternativas ?? []) {
    textos.set(alternativa.id, alternativa.texto);
    for (const opcion of alternativa.complemento?.alternativas ?? []) textos.set(opcion.id, opcion.texto);
  }
  return textos;
}
