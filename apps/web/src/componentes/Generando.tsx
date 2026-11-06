"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";

import { useViaje } from "@/estado/ProveedorDeViaje";
import { problemaDe, type Problema } from "@/estado/useCuestionario";

import { AvisoDeError, Cargando } from "./Estado";
import estilos from "./Generando.module.css";
import ui from "./ui.module.css";

// Las cuatro etapas del motor (ficha del prototipo, pantallas 10 y 11).
export const ETAPAS = [
  "Filtramos por presupuesto y tamaño del grupo",
  "Dejamos fuera lo que no conviene a tu salud",
  "Ordenamos según lo que quieren hacer",
  "Revisamos que todo cuadre",
];
const RITMO_MS = 700;

type Estado = { tipo: "en-curso" } | { tipo: "listo"; itinerarioId: string } | { tipo: "error"; problema: Problema };

export function Etapas({ actual, listo }: { actual: number; listo: boolean }) {
  return (
    <ol className={estilos.etapas}>
      {ETAPAS.map((etapa, indice) => {
        const estado = listo || indice < actual ? "hecho" : indice === actual ? "en-curso" : "pendiente";
        const lectura = { hecho: "hecho", "en-curso": "en curso", pendiente: "pendiente" }[estado];
        return (
          <li key={etapa} className={estilos.etapa} data-estado={estado}>
            <span className={estilos.marca} aria-hidden="true">
              {estado === "hecho" ? "✓" : ""}
            </span>
            <span>
              {etapa}
              <span className={estilos.oculto}> ({lectura})</span>
            </span>
          </li>
        );
      })}
    </ol>
  );
}

/** Pide el itinerario a la API (ADR-05: la respuesta llega con el itinerario armado) y muestra las etapas. */
export function Generando() {
  const { api, sesion, guardarSesion } = useViaje();
  const { perfilId, token } = sesion ?? {};
  const [estado, setEstado] = useState<Estado>({ tipo: "en-curso" });
  const [actual, setActual] = useState(0);
  const [intento, setIntento] = useState(0);
  const pedido = useRef<number | null>(null);
  const titulo = useRef<HTMLHeadingElement>(null);

  useEffect(() => {
    if (!perfilId || !token || pedido.current === intento) return; // una sola solicitud por intento
    pedido.current = intento;
    api()
      .generarItinerario(perfilId, token)
      .then((itinerario) => {
        guardarSesion({ perfilId, token, itinerarioId: itinerario.id });
        setEstado({ tipo: "listo", itinerarioId: itinerario.id });
      })
      .catch((e: unknown) => setEstado({ tipo: "error", problema: problemaDe(e) }));
  }, [api, perfilId, token, guardarSesion, intento]);

  useEffect(() => {
    if (estado.tipo !== "en-curso") return;
    const reloj = window.setInterval(() => setActual((n) => Math.min(n + 1, ETAPAS.length - 1)), RITMO_MS);
    return () => window.clearInterval(reloj);
  }, [estado.tipo]);

  useEffect(() => {
    if (estado.tipo === "listo") titulo.current?.focus();
  }, [estado.tipo]);

  if (sesion === undefined) return <Cargando texto="Preparando tu itinerario…" />;
  if (sesion === null) {
    return (
      <main className={estilos.pagina}>
        <AvisoDeError mensaje="Primero responde las preguntas para armar tu itinerario." />
        <Link href="/preguntas" className={ui.botonPrincipal}>
          Responder las preguntas
        </Link>
      </main>
    );
  }
  if (estado.tipo === "error") {
    return (
      <AvisoDeError
        {...estado.problema}
        onReintentar={() => {
          setEstado({ tipo: "en-curso" });
          setActual(0);
          setIntento((n) => n + 1);
        }}
      />
    );
  }

  const listo = estado.tipo === "listo";
  return (
    <main className={estilos.pagina}>
      <div aria-live="polite">
        <h1 ref={titulo} tabIndex={-1} className={estilos.titulo}>
          {listo ? "Tu itinerario está listo" : "Armando tu itinerario"}
        </h1>
      </div>
      <p className={estilos.bajada}>
        Con tus respuestas elegimos qué hacer, dónde comer y dónde alojar, sin pasarnos de tu presupuesto.
      </p>
      <Etapas actual={actual} listo={listo} />
      {listo ? (
        <Link href={`/itinerario/${estado.itinerarioId}`} className={ui.botonPrincipal}>
          Ver mi itinerario
        </Link>
      ) : null}
    </main>
  );
}
