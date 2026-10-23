/** Textos derivados de las respuestas para el resumen y el itinerario. */

import type { Alergeno, Personas } from "@/api/esquema";

const PESOS = new Intl.NumberFormat("es-CL", { maximumFractionDigits: 0 });

export function pesos(valor: number): string {
  return `$${PESOS.format(valor)}`;
}

const PERSONAS: Record<Personas, string> = {
  "solo-yo": "1 persona",
  "dos-personas": "2 personas",
  "de-3-a-5": "3 a 5 personas",
  "6-o-mas": "6 o más personas",
};

export function personas(valor: Personas): string {
  return PERSONAS[valor];
}

export function dias(cantidad: number): string {
  return cantidad === 1 ? "1 día" : `${cantidad} días`;
}

/** «gluten», «gluten y leche», «gluten, leche y soya», con los nombres del cuestionario en minúscula. */
export function enumerar(nombres: readonly string[]): string {
  const bajos = nombres.map((n) => n.toLowerCase());
  if (bajos.length <= 1) return bajos.join("");
  return `${bajos.slice(0, -1).join(", ")} y ${bajos.at(-1)}`;
}

export function nombresDeAlergenos(alergenos: readonly Alergeno[], textos: ReadonlyMap<string, string>): string[] {
  return alergenos.map((a) => textos.get(a) ?? a);
}
