import Link from "next/link";

import { Logo } from "@/componentes/Logo";
import ui from "@/componentes/ui.module.css";

import estilos from "./inicio.module.css";

const TEMAS = ["Cuántos viajan", "Tu presupuesto", "Qué quieren hacer", "Cuidados de salud", "El motivo del viaje"];

export default function Inicio() {
  return (
    <main className={estilos.pagina}>
      <header className={estilos.cabecera}>
        <Logo />
        <span className={ui.chip}>Valdivia</span>
      </header>
      <section className={estilos.portada} aria-labelledby="titulo-inicio">
        <h1 id="titulo-inicio" className={estilos.titulo}>
          Tu viaje a Valdivia en 5 preguntas
        </h1>
        <p className={estilos.bajada}>Te armamos un itinerario que respeta tu presupuesto, tu grupo y tu salud.</p>
      </section>
      <section className={estilos.temas} aria-labelledby="titulo-temas">
        <h2 id="titulo-temas" className={estilos.subtitulo}>
          Te vamos a preguntar
        </h2>
        <ul className={estilos.lista}>
          {TEMAS.map((tema, indice) => (
            <li key={tema} className={estilos.tema}>
              <span className={estilos.numero} aria-hidden="true">
                {indice + 1}
              </span>
              {tema}
            </li>
          ))}
        </ul>
      </section>
      <div className={estilos.pie}>
        <Link href="/preguntas" className={ui.botonPrincipal}>
          Empezar
        </Link>
        <p className={estilos.nota}>No necesitas crear una cuenta.</p>
      </div>
    </main>
  );
}
