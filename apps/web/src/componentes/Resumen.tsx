"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";

import { ErrorDeApi } from "@/api/cliente";
import type { DetalleError, PreguntaSalida } from "@/api/esquema";
import { enumerar, nombresDeAlergenos } from "@/estado/formato";
import { useViaje } from "@/estado/ProveedorDeViaje";
import {
  ALERGIA,
  desdeElPerfil,
  paraEnviar,
  PASOS,
  primerPasoPendiente,
  type Paso,
  type Respuestas,
} from "@/estado/respuestas";
import { problemaDe, textosDe, useCuestionario, type Problema } from "@/estado/useCuestionario";

import { AvisoDeError, Cargando, CodigoDeSoporte } from "./Estado";
import estilos from "./Resumen.module.css";
import ui from "./ui.module.css";

const NOMBRES: Record<Paso, string> = {
  duracion: "Días",
  p1: "Personas",
  p2: "Presupuesto",
  p3: "Actividades",
  p4: "Salud",
  p5: "Motivo",
};

export function textoDeRespuesta(preguntas: readonly PreguntaSalida[], respuestas: Respuestas, paso: Paso): string {
  const textos = textosDe(preguntas, paso);
  const valor = respuestas[paso];
  const texto = valor ? (textos.get(valor) ?? valor) : "Sin responder";
  if (paso !== "p4" || respuestas.p4 !== ALERGIA || respuestas.alergenos.length === 0) return texto;
  return `${texto}: ${enumerar(nombresDeAlergenos(respuestas.alergenos, textos))}`;
}

export function ListaDeRespuestas({ preguntas, respuestas }: { preguntas: PreguntaSalida[]; respuestas: Respuestas }) {
  return (
    <dl className={estilos.lista}>
      {PASOS.map((paso) => (
        <div key={paso} className={estilos.fila}>
          <dt className={estilos.nombre}>{NOMBRES[paso]}</dt>
          <dd className={estilos.valor}>{textoDeRespuesta(preguntas, respuestas, paso)}</dd>
          <dd className={estilos.accion}>
            <Link
              href={`/preguntas?paso=${paso}&volver=resumen`}
              className={ui.enlace}
              aria-label={`Cambiar ${NOMBRES[paso].toLowerCase()}`}
            >
              Cambiar
            </Link>
          </dd>
        </div>
      ))}
    </dl>
  );
}

/** Revisa las respuestas, crea o edita el perfil en la API y sigue a la generación. */
export function Resumen() {
  const viaje = useViaje();
  const router = useRouter();
  const { preguntas, error, reintentar } = useCuestionario();
  const [perfilConsultado, setPerfilConsultado] = useState(false);
  const [enviando, setEnviando] = useState(false);
  const [problema, setProblema] = useState<(Problema & { detalles: readonly DetalleError[] }) | null>(null);
  const { api, sesion, respuestas, reemplazarRespuestas, guardarSesion } = viaje;
  const pendiente = primerPasoPendiente(respuestas);

  // Al volver desde el itinerario o tras recargar, las respuestas se traen del perfil guardado.
  const debeCargar = pendiente !== null && Boolean(sesion);
  useEffect(() => {
    if (!debeCargar || !sesion) return;
    let vigente = true;
    api()
      .leerPerfil(sesion.perfilId, sesion.token)
      .then((perfil) => vigente && reemplazarRespuestas(desdeElPerfil(perfil.respuestas)))
      .catch(() => undefined) // sin perfil válido, el resumen pide completar las preguntas
      .finally(() => vigente && setPerfilConsultado(true));
    return () => {
      vigente = false;
    };
  }, [api, debeCargar, sesion, reemplazarRespuestas]);

  async function armar() {
    setEnviando(true);
    setProblema(null);
    const cuerpo = paraEnviar(respuestas);
    try {
      let perfilId = sesion?.perfilId;
      let token = sesion?.token;
      try {
        if (perfilId && token) await api().editarRespuestas(perfilId, token, cuerpo);
      } catch (e) {
        // Si el perfil de esta pestaña ya no existe, se crea uno nuevo con las mismas respuestas.
        if (!(e instanceof ErrorDeApi) || ![401, 403, 404].includes(e.estado)) throw e;
        perfilId = undefined;
      }
      if (!perfilId || !token) {
        const creado = await api().crearPerfil(cuerpo);
        perfilId = creado.id;
        token = creado.token;
      }
      guardarSesion({ perfilId, token });
      router.push("/generando");
    } catch (e) {
      setProblema({ ...problemaDe(e), detalles: e instanceof ErrorDeApi ? e.detalles : [] });
      setEnviando(false);
    }
  }

  const cargandoPerfil = debeCargar && !perfilConsultado;
  if (error) return <AvisoDeError {...error} onReintentar={reintentar} />;
  if (!preguntas || sesion === undefined || cargandoPerfil) return <Cargando texto="Cargando tus respuestas…" />;

  return (
    <main className={estilos.pagina}>
      <p className={estilos.etiqueta}>Resumen</p>
      <h1 className={estilos.titulo}>Revisa tus respuestas</h1>
      <p className={estilos.ayuda}>Puedes cambiar cualquiera antes de armar tu itinerario.</p>
      <ListaDeRespuestas preguntas={preguntas} respuestas={respuestas} />
      {problema ? (
        <div role="alert" className={ui.aviso}>
          <p className={estilos.problema}>{problema.mensaje}</p>
          {problema.detalles.length ? (
            <ul>
              {problema.detalles.map((d) => (
                <li key={`${d.campo}-${d.mensaje}`}>{d.mensaje}</li>
              ))}
            </ul>
          ) : null}
          <CodigoDeSoporte codigo={problema.codigoDeSoporte} />
        </div>
      ) : null}
      <div className={estilos.pie}>
        {pendiente ? (
          <Link href={`/preguntas?paso=${pendiente}&volver=resumen`} className={ui.botonPrincipal}>
            Completar las preguntas
          </Link>
        ) : (
          <button type="button" className={ui.botonPrincipal} onClick={armar} disabled={enviando}>
            {enviando ? "Guardando tus respuestas…" : "Ver mi itinerario"}
          </button>
        )}
      </div>
    </main>
  );
}
