"use client";

import { useEffect, useId, useRef, type CSSProperties, type FormEvent } from "react";

import type { Alergeno, PreguntaSalida } from "@/api/esquema";
import { ALERGENOS, ALERGIA, faltaEn, requiereConsentimiento, type Paso, type Respuestas } from "@/estado/respuestas";

import estilos from "./Pregunta.module.css";
import ui from "./ui.module.css";

// Columnas en móvil y en escritorio, como en el prototipo (páginas 3 a 8 y 15 a 20).
const COLUMNAS: Record<Paso, [number, number]> = {
  duracion: [3, 5],
  p1: [2, 2],
  p2: [1, 2],
  p3: [2, 2],
  p4: [1, 1],
  p5: [2, 3],
};

/** El símbolo del ícono, según el id de la alternativa: `$` a más presupuesto, y el número de días. */
function icono(paso: Paso, id: string): string | null {
  if (paso === "duracion") return id.split("-")[0] ?? null;
  if (paso === "p2")
    return "$".repeat(["hasta-150000", "150000-a-400000", "400000-a-800000", "mas-de-800000"].indexOf(id) + 1);
  return null;
}

function esAlergeno(id: string): id is Alergeno {
  return (ALERGENOS as readonly string[]).includes(id);
}

export type PropiedadesDePregunta = {
  pregunta: PreguntaSalida;
  paso: Paso;
  /** Posición entre P1 y P5; `null` en «Antes de empezar». */
  numero: number | null;
  total: number;
  respuestas: Respuestas;
  textoContinuar: string;
  onResponder(valor: string): void;
  onAlergenos(alergenos: Alergeno[]): void;
  onConsentimiento(valor: boolean): void;
  onContinuar(): void;
  onVolver(): void;
};

export function Pregunta(props: PropiedadesDePregunta) {
  const { pregunta, paso, numero, total, respuestas } = props;
  const titulo = useRef<HTMLHeadingElement>(null);
  const idAyuda = useId();
  const idPista = useId();
  const idTitulo = useId();
  const falta = faltaEn(respuestas, paso);
  const elegida = pregunta.alternativas.find((a) => a.id === respuestas[paso]);
  const complemento = paso === "p4" && respuestas.p4 === ALERGIA ? elegida?.complemento : null;
  const [columnas, columnasEscritorio] = COLUMNAS[paso];

  useEffect(() => {
    titulo.current?.focus(); // al cambiar de paso, el lector de pantalla parte por la pregunta
  }, [paso]);

  function continuar(evento: FormEvent) {
    evento.preventDefault();
    if (!falta) props.onContinuar();
  }

  function alternarAlergeno(alergeno: string, marcado: boolean) {
    if (!esAlergeno(alergeno)) return; // un id que el contrato ya no tiene no se manda
    const otros = respuestas.alergenos.filter((a) => a !== alergeno);
    props.onAlergenos(marcado ? [...otros, alergeno] : otros);
  }

  return (
    <main className={estilos.pagina}>
      <div className={estilos.cabecera}>
        <button type="button" className={estilos.volver} onClick={props.onVolver} aria-label="Volver">
          <span aria-hidden="true">←</span>
        </button>
        <p className={estilos.etiqueta}>{pregunta.etiqueta}</p>
      </div>
      {numero !== null ? (
        <div
          className={estilos.progreso}
          role="progressbar"
          aria-label="Avance del cuestionario"
          aria-valuemin={0}
          aria-valuemax={total}
          aria-valuenow={numero}
          aria-valuetext={pregunta.etiqueta}
        >
          <div className={estilos.progresoValor} style={{ width: `${(numero / total) * 100}%` }} />
        </div>
      ) : null}
      <form className={estilos.formulario} onSubmit={continuar} noValidate>
        <fieldset className={estilos.grupo} aria-describedby={idAyuda} aria-labelledby={idTitulo}>
          <legend className={estilos.leyendaOculta}>{pregunta.titulo}</legend>
          <h1 id={idTitulo} ref={titulo} tabIndex={-1} className={estilos.titulo}>
            {pregunta.titulo}
          </h1>
          <p id={idAyuda} className={estilos.ayuda}>
            {pregunta.ayuda}
          </p>
          {pregunta.aviso ? <p className={ui.aviso}>{pregunta.aviso}</p> : null}
          <div
            className={estilos.opciones}
            style={
              {
                "--columnas": columnas,
                "--columnas-escritorio": columnasEscritorio,
              } as CSSProperties
            }
          >
            {pregunta.alternativas.map((alternativa) => {
              const simbolo = icono(paso, alternativa.id);
              return (
                <label key={alternativa.id} className={estilos.opcion}>
                  {simbolo ? (
                    <span className={estilos.icono} aria-hidden="true">
                      {simbolo}
                    </span>
                  ) : null}
                  <span className={estilos.textos}>
                    <span className={estilos.textoOpcion}>{alternativa.texto}</span>
                    {alternativa.detalle ? <span className={estilos.detalle}>{alternativa.detalle}</span> : null}
                  </span>
                  <input
                    type="radio"
                    className={estilos.radio}
                    name={pregunta.id}
                    value={alternativa.id}
                    checked={respuestas[paso] === alternativa.id}
                    onChange={() => props.onResponder(alternativa.id)}
                  />
                </label>
              );
            })}
          </div>
        </fieldset>
        {complemento ? (
          <fieldset className={estilos.complemento}>
            <legend className={estilos.subtitulo}>{complemento.titulo}</legend>
            <p className={estilos.ayuda}>{complemento.ayuda}</p>
            <div className={estilos.opciones} style={{ "--columnas": 2, "--columnas-escritorio": 3 } as CSSProperties}>
              {complemento.alternativas
                .filter((a) => esAlergeno(a.id))
                .map((alternativa) => (
                  <label key={alternativa.id} className={estilos.opcion}>
                    <span className={estilos.textos}>
                      <span className={estilos.textoOpcion}>{alternativa.texto}</span>
                    </span>
                    <input
                      type="checkbox"
                      className={estilos.casilla}
                      name={complemento.id}
                      value={alternativa.id}
                      checked={respuestas.alergenos.includes(alternativa.id as Alergeno)}
                      onChange={(evento) => alternarAlergeno(alternativa.id, evento.target.checked)}
                    />
                  </label>
                ))}
            </div>
          </fieldset>
        ) : null}
        {pregunta.consentimiento && requiereConsentimiento(respuestas) ? (
          <label className={estilos.consentimiento}>
            <input
              type="checkbox"
              className={estilos.casilla}
              checked={respuestas.consentimiento_salud}
              onChange={(evento) => props.onConsentimiento(evento.target.checked)}
            />
            <span>{pregunta.consentimiento}</span>
          </label>
        ) : null}
        <div className={estilos.pie}>
          {falta ? (
            <p id={idPista} className={estilos.pista}>
              {falta}
            </p>
          ) : null}
          <button
            type="submit"
            className={ui.botonPrincipal}
            disabled={falta !== null}
            aria-describedby={falta ? idPista : undefined}
          >
            {props.textoContinuar}
          </button>
        </div>
      </form>
    </main>
  );
}
