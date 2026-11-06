"use client"; // reemplaza al layout raíz cuando es el layout el que falla

import "@/estilos/tokens.css";
import "./globals.css";

import ErrorDePagina from "./error";

/** Si falla el layout raíz (#38), Next no lo usa: esta página trae su propio documento, en español. */
export default function ErrorGlobal({ error, retry }: { error: unknown; retry: () => void }) {
  return (
    <html lang="es-CL">
      <body>
        <title>Algo salió mal · FiveQuestions</title>
        <ErrorDePagina error={error} retry={retry} />
      </body>
    </html>
  );
}
