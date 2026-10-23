import type { Metadata } from "next";

import { Generando } from "@/componentes/Generando";

export const metadata: Metadata = { title: "Armando tu itinerario · FiveQuestions" };

export default function PaginaDeGeneracion() {
  return <Generando />;
}
