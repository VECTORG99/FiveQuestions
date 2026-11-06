"use client"; // los límites de error de Next son componentes de cliente

import Link from "next/link";
import { useEffect, useRef } from "react";

import { CodigoDeSoporte } from "@/componentes/Estado";
import ui from "@/componentes/ui.module.css";

/** Si una pantalla falla al mostrarse (#38): mensaje en español, sin el detalle técnico, y una forma de seguir. */
export default function ErrorDePagina({ error, retry }: { error: unknown; retry: () => void }) {
  // En un error del servidor, Next entrega un `digest` que también queda en sus logs: sirve como código para soporte.
  const digest = error instanceof Error && "digest" in error && typeof error.digest === "string" ? error.digest : null;
  const titulo = useRef<HTMLHeadingElement>(null);
  // La pantalla cambia sin navegar: el foco va al título para que un lector de pantalla anuncie el fallo.
  useEffect(() => titulo.current?.focus(), []);
  return (
    <main className={ui.estado}>
      <h1 ref={titulo} tabIndex={-1}>
        Algo salió mal
      </h1>
      <p>Tuvimos un problema al mostrar esta página. Inténtalo de nuevo en unos segundos.</p>
      <CodigoDeSoporte codigo={digest} />
      <button type="button" className={ui.botonPrincipal} onClick={() => retry()}>
        Reintentar
      </button>
      <Link href="/" className={ui.enlace}>
        Volver al inicio
      </Link>
    </main>
  );
}
