import type { Metadata } from "next";

import { Generando } from "@/componentes/Generando";

export const metadata: Metadata = { title: "Armando tu itinerario · ViajaTú" };

export default function PaginaDeGeneracion() {
  return <Generando />;
}
