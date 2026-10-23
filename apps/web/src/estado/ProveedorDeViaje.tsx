"use client";

/**
 * Estado del viaje en el navegador. Las respuestas viven en memoria: P4 no se guarda en el dispositivo. Solo quedan
 * en `sessionStorage`, que se borra al cerrar la pestaña: el id del perfil, su token y el id del último itinerario.
 */

import {
  createContext,
  useCallback,
  useContext,
  useMemo,
  useRef,
  useState,
  useSyncExternalStore,
  type ReactNode,
} from "react";

import { crearCliente, type ClienteDeApi } from "@/api/cliente";
import type { Alergeno } from "@/api/esquema";

import { responder as conRespuesta, SIN_RESPUESTAS, type Paso, type Respuestas } from "./respuestas";

export type Sesion = { perfilId: string; token: string; itinerarioId?: string };

const CLAVE_SESION = "fivequestions.sesion";

const AL_CAMBIAR = "fivequestions:sesion";

function sesionDesde(texto: string | null): Sesion | null {
  try {
    const guardada: unknown = JSON.parse(texto ?? "null");
    if (typeof guardada !== "object" || guardada === null) return null;
    const { perfilId, token, itinerarioId } = guardada as Record<string, unknown>;
    if (typeof perfilId !== "string" || typeof token !== "string") return null;
    return { perfilId, token, ...(typeof itinerarioId === "string" ? { itinerarioId } : {}) };
  } catch {
    return null;
  }
}

function suscribir(avisar: () => void): () => void {
  window.addEventListener(AL_CAMBIAR, avisar);
  window.addEventListener("storage", avisar);
  return () => {
    window.removeEventListener(AL_CAMBIAR, avisar);
    window.removeEventListener("storage", avisar);
  };
}

const textoGuardado = () => window.sessionStorage.getItem(CLAVE_SESION);
// En el servidor no hay sessionStorage: `undefined` indica que todavía no se sabe si hay perfil.
const sinNavegador = () => undefined;

type Viaje = {
  /** El cliente de la API real; se crea al usarlo, en el navegador. */
  api(): ClienteDeApi;
  respuestas: Respuestas;
  responder(paso: Paso, valor: string): void;
  fijarAlergenos(alergenos: Alergeno[]): void;
  fijarConsentimiento(valor: boolean): void;
  reemplazarRespuestas(respuestas: Respuestas): void;
  /** `undefined` mientras no se lee `sessionStorage`; `null` si no hay perfil. */
  sesion: Sesion | null | undefined;
  guardarSesion(sesion: Sesion): void;
};

const ContextoDeViaje = createContext<Viaje | null>(null);

export function ProveedorDeViaje({ children }: { children: ReactNode }) {
  const [respuestas, setRespuestas] = useState<Respuestas>(SIN_RESPUESTAS);
  const texto = useSyncExternalStore(suscribir, textoGuardado, sinNavegador);
  const sesion = useMemo(() => (texto === undefined ? undefined : sesionDesde(texto)), [texto]);
  const cliente = useRef<ClienteDeApi | null>(null);

  const api = useCallback(() => (cliente.current ??= crearCliente()), []);
  const guardarSesion = useCallback((nueva: Sesion) => {
    window.sessionStorage.setItem(CLAVE_SESION, JSON.stringify(nueva));
    window.dispatchEvent(new Event(AL_CAMBIAR));
  }, []);

  const valor = useMemo<Viaje>(
    () => ({
      api,
      respuestas,
      responder: (paso, elegida) => setRespuestas((actuales) => conRespuesta(actuales, paso, elegida)),
      fijarAlergenos: (alergenos) => setRespuestas((actuales) => ({ ...actuales, alergenos })),
      fijarConsentimiento: (consentimiento_salud) =>
        setRespuestas((actuales) => ({ ...actuales, consentimiento_salud })),
      reemplazarRespuestas: setRespuestas,
      sesion,
      guardarSesion,
    }),
    [api, respuestas, sesion, guardarSesion],
  );

  return <ContextoDeViaje.Provider value={valor}>{children}</ContextoDeViaje.Provider>;
}

export function useViaje(): Viaje {
  const viaje = useContext(ContextoDeViaje);
  if (!viaje) throw new Error("useViaje se usa dentro de ProveedorDeViaje");
  return viaje;
}
