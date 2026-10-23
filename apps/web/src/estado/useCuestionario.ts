"use client";

import { useEffect, useState } from "react";

import { ErrorDeApi, MENSAJE_GENERICO } from "@/api/cliente";
import type { PreguntaSalida } from "@/api/esquema";

import { useViaje } from "./ProveedorDeViaje";

export function mensajeDe(error: unknown): string {
  return error instanceof ErrorDeApi ? error.message : MENSAJE_GENERICO;
}

/** Las preguntas de `GET /api/v1/cuestionario`, con su error y una forma de reintentar. */
export function useCuestionario() {
  const { api } = useViaje();
  const [preguntas, setPreguntas] = useState<PreguntaSalida[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [intento, setIntento] = useState(0);

  useEffect(() => {
    let vigente = true;
    api()
      .cuestionario()
      .then((cuestionario) => vigente && setPreguntas(cuestionario.preguntas))
      .catch((e: unknown) => vigente && setError(mensajeDe(e)));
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
