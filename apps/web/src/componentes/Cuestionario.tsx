"use client";

import { useRouter, useSearchParams } from "next/navigation";

import { MENSAJE_GENERICO } from "@/api/cliente";
import { useViaje } from "@/estado/ProveedorDeViaje";
import { esPaso, PASOS, type Paso } from "@/estado/respuestas";
import { useCuestionario } from "@/estado/useCuestionario";

import { AvisoDeError, Cargando } from "./Estado";
import { Pregunta } from "./Pregunta";

/** Las preguntas y alternativas vienen de `GET /api/v1/cuestionario`; cada paso tiene su URL (`?paso=p1`). */
export function Cuestionario() {
  const viaje = useViaje();
  const router = useRouter();
  const busqueda = useSearchParams();
  const { preguntas, error, reintentar } = useCuestionario();

  if (error) return <AvisoDeError mensaje={error} onReintentar={reintentar} />;
  if (!preguntas) return <Cargando texto="Cargando las preguntas…" />;

  const pedido = busqueda.get("paso");
  const paso: Paso = esPaso(pedido) ? pedido : "duracion";
  const pregunta = preguntas.find((p) => p.id === paso);
  if (!pregunta) return <AvisoDeError mensaje={MENSAJE_GENERICO} onReintentar={reintentar} />;
  const indice = PASOS.indexOf(paso);
  const alResumen = busqueda.get("volver") === "resumen";
  const siguiente = alResumen || paso === "p5" ? "/resumen" : `/preguntas?paso=${PASOS[indice + 1]}`;
  const anterior = indice === 0 ? "/" : `/preguntas?paso=${PASOS[indice - 1]}`;

  return (
    <Pregunta
      key={paso}
      pregunta={pregunta}
      paso={paso}
      numero={indice === 0 ? null : indice}
      total={PASOS.length - 1}
      respuestas={viaje.respuestas}
      textoContinuar={siguiente === "/resumen" ? "Ver resumen" : "Continuar"}
      onResponder={(valor) => viaje.responder(paso, valor)}
      onAlergenos={viaje.fijarAlergenos}
      onConsentimiento={viaje.fijarConsentimiento}
      onContinuar={() => router.push(siguiente)}
      onVolver={() => router.push(alResumen ? "/resumen" : anterior)}
    />
  );
}
