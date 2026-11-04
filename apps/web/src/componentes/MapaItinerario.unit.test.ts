// @vitest-environment node
import { describe, expect, it } from "vitest";

import type { ItemSalida } from "@/api/esquema";
import { COORDENADAS_ZONA, obtenerCoordenadas } from "./MapaItinerario";

const ITEM_CON_COORDENADAS: ItemSalida = {
  costo: 20000,
  es_ejemplo: false,
  franja: "manana",
  hora: "10:00",
  pedir_sin: [],
  porque: ["Queda en Costanera"],
  servicio: {
    id: "item-1",
    nombre: "Paseo Fluvial Valdivia",
    descripcion: "Navegación por el río Calle-Calle",
    tipo: "actividad",
    zona: "Costanera",
    latitud: -39.813,
    longitud: -73.248,
  },
};

const ITEM_SIN_COORDENADAS: ItemSalida = {
  costo: 35000,
  es_ejemplo: false,
  franja: "alojamiento",
  hora: "20:00",
  pedir_sin: [],
  porque: ["Buena ubicación"],
  servicio: {
    id: "item-2",
    nombre: "Cabaña Isla Teja",
    descripcion: "Alojamiento en Isla Teja",
    tipo: "alojamiento",
    zona: "Isla Teja",
  },
};

describe("obtenerCoordenadas", () => {
  it("obtiene coordenadas exactas si el servicio las incluye", () => {
    const coords = obtenerCoordenadas(ITEM_CON_COORDENADAS);
    expect(coords).toEqual([-73.248, -39.813]);
  });

  it("obtiene coordenadas de referencia por zona si el servicio no tiene latitud/longitud", () => {
    const coords = obtenerCoordenadas(ITEM_SIN_COORDENADAS);
    expect(coords).toEqual([-73.253, -39.8085]);
  });

  it("define coordenadas de respaldo para todas las zonas de Valdivia", () => {
    expect(COORDENADAS_ZONA["Centro"]).toBeDefined();
    expect(COORDENADAS_ZONA["Costanera"]).toBeDefined();
    expect(COORDENADAS_ZONA["Isla Teja"]).toBeDefined();
    expect(COORDENADAS_ZONA["Niebla"]).toBeDefined();
    expect(COORDENADAS_ZONA["Torobayo"]).toBeDefined();
    expect(COORDENADAS_ZONA["Punucapa"]).toBeDefined();
    expect(COORDENADAS_ZONA["Costa y Bosque"]).toBeDefined();
  });
});
