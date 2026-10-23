import type { Metadata } from "next";

import { Itinerario } from "@/componentes/Itinerario";

export const metadata: Metadata = { title: "Tu itinerario · FiveQuestions" };

export default async function PaginaDeItinerario({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  return <Itinerario id={id} />;
}
