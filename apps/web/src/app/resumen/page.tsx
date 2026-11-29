import type { Metadata } from "next";

import { Resumen } from "@/componentes/Resumen";

export const metadata: Metadata = { title: "Resumen · ViajaTú" };

export default function PaginaDeResumen() {
  return <Resumen />;
}
