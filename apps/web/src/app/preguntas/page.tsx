import type { Metadata } from "next";
import { Suspense } from "react";

import { Cuestionario } from "@/componentes/Cuestionario";
import { Cargando } from "@/componentes/Estado";

export const metadata: Metadata = { title: "Preguntas · FiveQuestions" };

export default function PaginaDePreguntas() {
  return (
    <Suspense fallback={<Cargando texto="Cargando las preguntas…" />}>
      <Cuestionario />
    </Suspense>
  );
}
