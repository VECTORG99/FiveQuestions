"use client";

import Link from "next/link";
import { useEffect, useRef, useState, type KeyboardEvent } from "react";

import type { ItemSalida, ItinerarioSalida, PerfilSalida, PreguntaSalida } from "@/api/esquema";
import { dias, enumerar, nombresDeAlergenos, personas, pesos } from "@/estado/formato";
import { useViaje } from "@/estado/ProveedorDeViaje";
import { ALERGIA, desdeElPerfil } from "@/estado/respuestas";
import { problemaDe, textosDe, useCuestionario, type Problema } from "@/estado/useCuestionario";

import { AvisoDeError, Cargando } from "./Estado";
import estilos from "./Itinerario.module.css";
import { MapaItinerario } from "./MapaItinerario";
import ui from "./ui.module.css";

function Tarjeta({ item, alergenos }: { item: ItemSalida; alergenos: ReadonlyMap<string, string> }) {
  const precio = item.costo === 0 ? "Sin costo" : pesos(item.costo);
  return (
    <article className={estilos.tarjeta}>
      <p className={estilos.lineaSuperior}>
        <span className={estilos.hora}>{item.hora}</span>
        <span className={estilos.precio}>
          {precio}
          {item.franja === "alojamiento" && item.costo > 0 ? " la noche" : ""}
        </span>
      </p>
      <h3 className={estilos.tituloTarjeta}>{item.servicio.nombre}</h3>
      {item.servicio.descripcion ? <p className={estilos.descripcion}>{item.servicio.descripcion}</p> : null}
      {item.pedir_sin.length ? (
        <p className={estilos.pedir}>Pide la opción sin {enumerar(nombresDeAlergenos(item.pedir_sin, alergenos))}.</p>
      ) : null}
      <p className={estilos.porque}>
        <strong>Por qué:</strong> {item.porque.join(" ")}
      </p>
      {item.es_ejemplo ? <p className={estilos.ejemplo}>Servicio de ejemplo, no es una reserva.</p> : null}
    </article>
  );
}

export type DatosDeItinerario = {
  itinerario: ItinerarioSalida;
  perfil: PerfilSalida;
  preguntas: PreguntaSalida[];
};

/** El itinerario como en el prototipo (pantallas 12, 13, 24 y 25), con datos reales de la API. */
export function VistaDeItinerario({ itinerario, perfil, preguntas }: DatosDeItinerario) {
  const [diaActivo, setDiaActivo] = useState(0);
  const [mostrarMapa, setMostrarMapa] = useState(false);
  const pestanas = useRef<(HTMLButtonElement | null)[]>([]);
  const respuestas = desdeElPerfil(perfil.respuestas); // las mismas respuestas que ve el resumen
  const alergenos = textosDe(preguntas, "p4");
  const conAlergia = respuestas.p4 === ALERGIA && respuestas.alergenos.length > 0;
  const grupo = personas(respuestas.p1 ?? "dos-personas"); // un perfil cargado siempre tiene p1
  const dentro = itinerario.costo_total <= itinerario.presupuesto;
  const avance = itinerario.presupuesto ? Math.min(itinerario.costo_total / itinerario.presupuesto, 1) : 0;
  const chips = [
    respuestas.p3 ? textosDe(preguntas, "p3").get(respuestas.p3) : undefined,
    ...(conAlergia ? nombresDeAlergenos(respuestas.alergenos, alergenos).map((a) => `Sin ${a.toLowerCase()}`) : []),
    respuestas.p5 ? textosDe(preguntas, "p5").get(respuestas.p5) : undefined,
  ].filter((chip): chip is string => Boolean(chip));
  const presupuesto = respuestas.p2 ? textosDe(preguntas, "p2").get(respuestas.p2) : undefined;
  const dia = itinerario.dias[diaActivo];

  function moverCon(evento: KeyboardEvent<HTMLButtonElement>) {
    const total = itinerario.dias.length;
    let destino: number;
    switch (evento.key) {
      case "ArrowRight":
        destino = (diaActivo + 1) % total;
        break;
      case "ArrowLeft":
        destino = (diaActivo - 1 + total) % total;
        break;
      case "Home":
        destino = 0;
        break;
      case "End":
        destino = total - 1;
        break;
      default:
        return;
    }
    evento.preventDefault();
    setDiaActivo(destino);
    pestanas.current[destino]?.focus();
  }

  return (
    <main className={estilos.pagina}>
      <header className={estilos.cabecera}>
        <p className={estilos.marca}>FiveQuestions</p>
        <Link href="/resumen" className={ui.enlace}>
          Cambiar respuestas
        </Link>
      </header>
      <h1 className={estilos.titulo}>Tu viaje a Valdivia</h1>
      <p className={estilos.subtitulo}>
        {dias(itinerario.dias.length)}, {grupo.toLowerCase()}
      </p>
      <ul className={estilos.chips} aria-label="Tus respuestas">
        {chips.map((chip, indice) => (
          <li key={`${indice}-${chip}`} className={ui.chip}>
            {chip}
          </li>
        ))}
        {presupuesto ? <li className={`${ui.chip} ${estilos.soloEscritorio}`}>{presupuesto}</li> : null}
      </ul>
      <div className={estilos.cuerpo}>
        <aside className={estilos.lateral} aria-label="Total y avisos">
          {itinerario.estado === "desactualizado" ? (
            <div role="status" className={`${ui.aviso} ${estilos.desactualizado}`}>
              <p>Cambiaste tus respuestas después de armar este itinerario.</p>
              <Link href="/generando" className={ui.enlace}>
                Armar uno nuevo
              </Link>
            </div>
          ) : null}
          <section className={estilos.total} aria-labelledby="titulo-total">
            <p className={estilos.lineaSuperior}>
              <span id="titulo-total" className={estilos.etiquetaTotal}>
                Total estimado
              </span>
              {dentro ? <span className={estilos.dentro}>Dentro de tu presupuesto</span> : null}
            </p>
            <p className={estilos.monto}>{pesos(itinerario.costo_total)}</p>
            <div className={estilos.barra} aria-hidden="true">
              <div className={estilos.barraValor} style={{ width: `${avance * 100}%` }} />
            </div>
            <p className={estilos.maximo}>
              Máximo {pesos(itinerario.presupuesto)} para {grupo.toLowerCase()}
            </p>
          </section>
          {conAlergia ? (
            <p className={ui.aviso}>
              Las comidas cumplen con tu respuesta de salud. Donde lo indicamos, pide la opción sin{" "}
              {enumerar(nombresDeAlergenos(respuestas.alergenos, alergenos))}, informada por cada local.
            </p>
          ) : null}
          {itinerario.avisos.map((aviso, indice) => (
            <p key={`${indice}-${aviso}`} className={ui.aviso}>
              {aviso}
            </p>
          ))}
          <Link href="/resumen" className={`${ui.botonPrincipal} ${ui.botonSecundario} ${estilos.soloEscritorio}`}>
            Cambiar respuestas
          </Link>
        </aside>
        <section className={estilos.dias} aria-label="Itinerario por día">
          <div role="tablist" aria-label="Días del viaje" className={estilos.pestanas}>
            {itinerario.dias.map((d, indice) => (
              <button
                key={d.dia}
                ref={(boton) => {
                  pestanas.current[indice] = boton;
                }}
                type="button"
                role="tab"
                id={`pestana-${d.dia}`}
                aria-controls={`panel-${d.dia}`}
                aria-selected={indice === diaActivo}
                tabIndex={indice === diaActivo ? 0 : -1}
                className={estilos.pestana}
                onClick={() => setDiaActivo(indice)}
                onKeyDown={moverCon}
              >
                Día {d.dia}
              </button>
            ))}
          </div>
          {dia ? (
            <div role="tabpanel" id={`panel-${dia.dia}`} aria-labelledby={`pestana-${dia.dia}`} tabIndex={0}>
              <h2 className={estilos.tituloDia}>Día {dia.dia}</h2>
              {dia.items.length ? (
                <>
                  <div className={estilos.tarjetas}>
                    {dia.items.map((item, indice) => (
                      <Tarjeta key={`${indice}-${item.hora}-${item.servicio.id}`} item={item} alergenos={alergenos} />
                    ))}
                  </div>
                  <div className={estilos.seccionMapa}>
                    <button
                      type="button"
                      className={`${ui.botonPrincipal} ${ui.botonSecundario} ${estilos.botonMapa}`}
                      onClick={() => setMostrarMapa((prev) => !prev)}
                      aria-expanded={mostrarMapa}
                    >
                      {mostrarMapa ? "Ocultar mapa" : "Ver mapa"}
                    </button>
                    {mostrarMapa ? <MapaItinerario items={dia.items} dia={dia.dia} /> : null}
                  </div>
                </>
              ) : (
                <p className={ui.aviso}>Este día no tiene actividades que cumplan todas tus respuestas.</p>
              )}
            </div>
          ) : null}
        </section>
      </div>
      <Link href="/resumen" className={`${ui.botonPrincipal} ${ui.botonSecundario} ${estilos.soloMovil}`}>
        Cambiar respuestas
      </Link>
    </main>
  );
}

/** Carga el itinerario y el perfil con el token de esta pestaña. */
export function Itinerario({ id }: { id: string }) {
  const { api, sesion, reemplazarRespuestas } = useViaje();
  const { preguntas, error: errorCuestionario, reintentar } = useCuestionario();
  const [datos, setDatos] = useState<Omit<DatosDeItinerario, "preguntas"> | null>(null);
  const [error, setError] = useState<Problema | null>(null);

  useEffect(() => {
    if (!sesion) return;
    let vigente = true;
    Promise.all([api().leerItinerario(id, sesion.token), api().leerPerfil(sesion.perfilId, sesion.token)])
      .then(([itinerario, perfil]) => {
        if (!vigente) return;
        setDatos({ itinerario, perfil });
        reemplazarRespuestas(desdeElPerfil(perfil.respuestas)); // para «Cambiar respuestas»
      })
      .catch((e: unknown) => vigente && setError(problemaDe(e)));
    return () => {
      vigente = false;
    };
  }, [api, id, sesion, reemplazarRespuestas]);

  if (sesion === null) {
    return (
      <main className={estilos.pagina}>
        <AvisoDeError mensaje="Este itinerario solo se puede ver en la pestaña donde lo armaste." />
        <Link href="/preguntas" className={ui.botonPrincipal}>
          Responder las preguntas
        </Link>
      </main>
    );
  }
  if (errorCuestionario) return <AvisoDeError {...errorCuestionario} onReintentar={reintentar} />;
  if (error) {
    return (
      <main className={estilos.pagina}>
        <AvisoDeError {...error} onReintentar={() => setError(null)} />
        <Link href="/preguntas" className={ui.botonPrincipal}>
          Responder las preguntas
        </Link>
      </main>
    );
  }
  if (!datos || !preguntas) return <Cargando texto="Cargando tu itinerario…" />;
  return <VistaDeItinerario itinerario={datos.itinerario} perfil={datos.perfil} preguntas={preguntas} />;
}
