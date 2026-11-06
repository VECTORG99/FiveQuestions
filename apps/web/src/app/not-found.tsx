import type { Metadata } from "next";
import Link from "next/link";

import ui from "@/componentes/ui.module.css";

export const metadata: Metadata = { title: "Página no encontrada · FiveQuestions" };

/** Una dirección que no existe (#38): en español y con un camino de vuelta, en vez de la página 404 de Next. */
export default function NoEncontrada() {
  return (
    <main className={ui.estado}>
      <h1>No encontramos esta página</h1>
      <p>Puede que el enlace esté incompleto o que la página ya no exista.</p>
      <Link href="/" className={ui.botonPrincipal}>
        Volver al inicio
      </Link>
    </main>
  );
}
