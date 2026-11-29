/**
 * Datos con la forma exacta del contrato para las pruebas unitarias de componentes. Los textos son los del
 * cuestionario de la API; el flujo contra la API real y la semilla lo prueban los e2e (#36).
 */

import type { ItinerarioSalida, PerfilSalida, PreguntaSalida } from "@/api/esquema";

const alternativas = (pares: [string, string][]) => pares.map(([id, texto]) => ({ id, texto }));

export const PREGUNTAS: PreguntaSalida[] = [
  {
    id: "duracion",
    etiqueta: "Antes de empezar",
    titulo: "¿Cuántos días vas a estar en Valdivia?",
    ayuda: "Así sabemos cuántos días planificar.",
    alternativas: alternativas([
      ["1-dia", "1 día"],
      ["2-dias", "2 días"],
    ]),
  },
  {
    id: "p1",
    etiqueta: "Pregunta 1 de 5",
    titulo: "¿Cuántas personas viajan?",
    ayuda: "Cuenta a todo el grupo, incluidos niños.",
    alternativas: alternativas([
      ["solo-yo", "Solo yo"],
      ["dos-personas", "Dos personas"],
    ]),
  },
  {
    id: "p2",
    etiqueta: "Pregunta 2 de 5",
    titulo: "¿Cuál es el presupuesto estimativo con el cual cuentas?",
    ayuda: "Para todo el grupo y todos los días, sin contar el viaje hasta Valdivia.",
    alternativas: alternativas([["150000-a-400000", "Entre $150.000 y $400.000"]]),
  },
  {
    id: "p3",
    etiqueta: "Pregunta 3 de 5",
    titulo: "¿Qué les gustaría hacer?",
    ayuda: "Elige lo que más les interesa.",
    alternativas: alternativas([["naturaleza", "Naturaleza"]]),
  },
  {
    id: "p4",
    etiqueta: "Pregunta 4 de 5",
    titulo: "¿Alguien del grupo necesita cuidados de salud?",
    ayuda: "Si hay más de una, elige la que más limita lo que pueden hacer.",
    alternativas: [
      { id: "ninguna", texto: "No, nadie" },
      {
        id: "alergia-alimentaria",
        texto: "Alergia alimentaria",
        complemento: {
          id: "alergenos",
          titulo: "¿A qué alimentos son alérgicos?",
          ayuda: "Marca todos los que correspondan.",
          alternativas: alternativas([
            ["gluten", "Gluten"],
            ["leche", "Leche"],
          ]),
        },
      },
    ],
  },
  {
    id: "p5",
    etiqueta: "Pregunta 5 de 5",
    titulo: "¿Cuál es el motivo principal del viaje?",
    ayuda: "Nos ayuda a ordenar lo que te recomendamos.",
    alternativas: alternativas([["descansar", "Descansar"]]),
  },
];

export const PERFIL: PerfilSalida = {
  id: "8d3f0c0e-0000-4000-8000-000000000001",
  version: 1,
  actualizado_en: "2026-10-22T12:00:00Z",
  respuestas: {
    duracion: "2-dias",
    p1: "dos-personas",
    p2: "150000-a-400000",
    p3: "naturaleza",
    p4: "alergia-alimentaria",
    alergenos: ["gluten"],
    p5: "descansar",
  },
};

// Coordenadas de prueba en el centro de Valdivia: el mercado y la costanera comparten punto a propósito (#77).
const servicio = (
  id: string,
  tipo: "actividad" | "gastronomia" | "alojamiento",
  nombre: string,
  [latitud, longitud]: [number, number],
) => ({
  id,
  tipo,
  nombre,
  zona: "Centro",
  descripcion: `Descripción de ${nombre}`,
  latitud,
  longitud,
});

export const ITINERARIO: ItinerarioSalida = {
  id: "8d3f0c0e-0000-4000-8000-000000000002",
  perfil_id: PERFIL.id,
  perfil_version: 1,
  estado: "vigente",
  origen: "heuristico",
  presupuesto: 400_000,
  costo_total: 136_000,
  avisos: [],
  version_motor: "motor",
  version_pesos: "pesos",
  version_prompt: null,
  creado_en: "2026-10-22T12:00:00Z",
  dias: [
    {
      dia: 1,
      items: [
        {
          franja: "manana",
          hora: "10:00",
          servicio: servicio("mercado", "actividad", "Mercado Fluvial", [-39.8137, -73.2475]),
          costo: 0,
          porque: ["Elegiste naturaleza.", "Sin costo."],
          es_ejemplo: true,
          pedir_sin: [],
        },
        {
          franja: "almuerzo",
          hora: "13:00",
          servicio: servicio("costanera", "gastronomia", "Almuerzo en la costanera", [-39.8137, -73.2475]),
          costo: 36_000,
          porque: ["Queda en Centro."],
          es_ejemplo: true,
          pedir_sin: ["gluten"],
        },
        {
          franja: "alojamiento",
          hora: "19:00",
          servicio: servicio("hostal", "alojamiento", "Hostal del río", [-39.8142, -73.2458]),
          costo: 100_000,
          porque: ["Un solo alojamiento para 1 noche, en Centro."],
          es_ejemplo: false, // servicio real: la tarjeta no se marca como ejemplo
          pedir_sin: [],
        },
      ],
    },
    { dia: 2, items: [] },
  ],
};
