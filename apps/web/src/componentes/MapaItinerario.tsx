"use client";

import "maplibre-gl/dist/maplibre-gl.css";

import type { Map as MapaMapLibre } from "maplibre-gl";
import { useEffect, useId, useMemo, useRef, useState } from "react";

import type { ItemSalida } from "@/api/esquema";

import { AvisoDeError } from "./Estado";
import estilos from "./MapaItinerario.module.css";

/** Teselas raster de OpenStreetMap salvo que se configure otro proveedor al compilar (ver .env.example). */
const TESELAS = process.env.NEXT_PUBLIC_MAPA_TESELAS_URL || "https://tile.openstreetmap.org/{z}/{x}/{y}.png";
const FUENTE = "teselas";
const ATRIBUCION =
  '&copy; <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener noreferrer">colaboradores de OpenStreetMap</a>';

export const ETIQUETA_DE_FRANJA: Record<ItemSalida["franja"], string> = {
  manana: "Mañana",
  almuerzo: "Almuerzo",
  tarde: "Tarde",
  alojamiento: "Alojamiento",
};

/** Un punto del mapa. Los ítems del día con las mismas coordenadas comparten marcador para no taparse. */
export type Lugar = { lngLat: [number, number]; items: ItemSalida[] };

/** Agrupa por punto los ítems con coordenadas y cuenta los que no tienen: nunca inventa una ubicación. */
export function lugaresDelDia(items: readonly ItemSalida[]): { lugares: Lugar[]; sinUbicacion: number } {
  const lugares = new Map<string, Lugar>();
  let sinUbicacion = 0;
  for (const item of items) {
    const { latitud, longitud } = item.servicio;
    if (latitud == null || longitud == null) {
      sinUbicacion += 1;
      continue;
    }
    const clave = `${latitud},${longitud}`;
    const lugar = lugares.get(clave) ?? { lngLat: [longitud, latitud], items: [] };
    lugar.items.push(item);
    lugares.set(clave, lugar);
  }
  return { lugares: [...lugares.values()], sinUbicacion };
}

/** Determina si un servicio proviene oficialmente de SERNATUR (#80). */
export function esSernatur(item: ItemSalida): boolean {
  if (item.es_ejemplo) return false;
  const { fuente, descripcion, id } = item.servicio;
  return (
    (fuente?.includes("SERNATUR") ?? false) ||
    descripcion.includes("SERNATUR") ||
    id.startsWith("vdv-sernatur-")
  );
}

/** Identifica si el ítem corresponde a un paquete turístico, tour operador, actividad o excursión de SERNATUR (#80). */
export function esPaqueteTuristico(item: ItemSalida): boolean {
  if (!esSernatur(item)) return false;
  if (item.servicio.tipo === "actividad") return true;
  const texto = `${item.servicio.nombre} ${item.servicio.descripcion}`.toLowerCase();
  return (
    texto.includes("receptiv") ||
    texto.includes("tour") ||
    texto.includes("turismo") ||
    texto.includes("excurs") ||
    texto.includes("naveg") ||
    texto.includes("viaje") ||
    texto.includes("outdoor")
  );
}

/** Extrae la URL de un sitio web oficial desde la propiedad o la descripción (#80). */
export function extraerSitioWeb(item: ItemSalida): string | null {
  if (item.servicio.sitio_web) return item.servicio.sitio_web;
  const coincidencia = /Web:\s*(https?:\/\/[^\s,]+)/i.exec(item.servicio.descripcion);
  return coincidencia ? coincidencia[1]! : null;
}

/** Lo que lee un lector de pantalla en el marcador: cada lugar con su franja y hora, y cuántos son si se agrupan. */
export function descripcionDelLugar(lugar: Lugar): string {
  const detalle = lugar.items
    .map((i) => {
      const oficial = esSernatur(i) ? " [SERNATUR]" : "";
      return `${i.servicio.nombre}${oficial} (${ETIQUETA_DE_FRANJA[i.franja]}, ${i.hora})`;
    })
    .join("; ");
  // El número visible del marcador va también en su nombre (WCAG 2.5.3).
  return lugar.items.length > 1 ? `${lugar.items.length} lugares: ${detalle}` : detalle;
}

export function notaSinUbicacion(sinUbicacion: number, total: number): string | null {
  if (sinUbicacion === 0) return null;
  if (sinUbicacion === total) return "Los lugares de este día no tienen ubicación para mostrarlos en el mapa.";
  if (sinUbicacion === 1) return "1 lugar de este día no tiene ubicación y no aparece en el mapa.";
  return `${sinUbicacion} lugares de este día no tienen ubicación y no aparecen en el mapa.`;
}

/** Textos de los controles de MapLibre, que por defecto vienen en inglés. */
function textosDelMapa(dia: number): Record<string, string> {
  return {
    "AttributionControl.ToggleAttribution": "Mostrar u ocultar la atribución",
    "AttributionControl.MapFeedback": "Comentarios sobre el mapa",
    "Map.Title": `Mapa del día ${dia}`,
    "Marker.Title": "Lugar del itinerario",
    "NavigationControl.ResetBearing": "Arrastra para girar el mapa; haz clic para volver al norte",
    "NavigationControl.ZoomIn": "Acercar",
    "NavigationControl.ZoomOut": "Alejar",
    "Popup.Close": "Cerrar",
    "CooperativeGesturesHandler.WindowsHelpText": "Usa Ctrl + rueda para acercar o alejar el mapa",
    "CooperativeGesturesHandler.MacHelpText": "Usa ⌘ + rueda para acercar o alejar el mapa",
    "CooperativeGesturesHandler.MobileHelpText": "Usa dos dedos para mover el mapa",
  };
}

/** Une clases de CSS Modules para el DOM que arma MapLibre, fuera de React. */
function clases(...nombres: (string | undefined)[]): string {
  return nombres.filter(Boolean).join(" ");
}

export function elementoDelMarcador(lugar: Lugar): HTMLElement {
  const marcador = document.createElement("div");
  const soloAlojamiento = lugar.items.every((i) => i.franja === "alojamiento");
  const tienePaquete = lugar.items.some(esPaqueteTuristico);
  const tieneSernatur = lugar.items.some(esSernatur);

  marcador.className = clases(
    estilos.marcador,
    soloAlojamiento ? estilos.marcadorAlojamiento : tienePaquete ? estilos.marcadorPaquete : undefined,
    tieneSernatur ? estilos.marcadorSernatur : undefined,
  );
  // MapLibre lo hace enfocable y abre el popup con Enter o Espacio.
  marcador.setAttribute("role", "button");
  marcador.setAttribute("aria-label", descripcionDelLugar(lugar));
  if (lugar.items.length > 1) marcador.textContent = String(lugar.items.length);
  return marcador;
}

export function contenidoDelPopup(lugar: Lugar): HTMLElement {
  const contenido = document.createElement("div");
  const lista = document.createElement("ul");
  lista.className = clases(estilos.popupLista);
  for (const item of lugar.items) {
    const fila = document.createElement("li");
    const franja = document.createElement("p");
    franja.className = clases(estilos.popupFranja);
    franja.textContent = `${ETIQUETA_DE_FRANJA[item.franja]} · ${item.hora}`;
    const nombre = document.createElement("p");
    nombre.className = clases(estilos.popupNombre);
    nombre.textContent = item.servicio.nombre; // textContent: el nombre del catálogo nunca se interpreta como HTML
    fila.append(franja, nombre);

    if (esSernatur(item)) {
      const insignia = document.createElement("span");
      insignia.className = clases(estilos.popupOficial);
      insignia.textContent = esPaqueteTuristico(item)
        ? "Paquete oficial SERNATUR"
        : "Registro oficial SERNATUR";
      fila.append(insignia);
    }

    const enlaceWeb = extraerSitioWeb(item);
    if (enlaceWeb) {
      const enlace = document.createElement("a");
      enlace.className = clases(estilos.popupEnlace);
      enlace.href = enlaceWeb;
      enlace.target = "_blank";
      enlace.rel = "noopener noreferrer";
      enlace.textContent = "Sitio web oficial";
      fila.append(enlace);
    }

    lista.append(fila);
  }
  const zona = document.createElement("p");
  zona.className = clases(estilos.popupZona);
  zona.textContent = `Zona: ${lugar.items[0]!.servicio.zona}`;
  contenido.append(lista, zona);
  return contenido;
}

/** Mapa de los lugares de un día (#77), con MapLibre y teselas abiertas, sin claves ni proveedores privativos. */
export function MapaItinerario({ items, dia }: { items: ItemSalida[]; dia: number }) {
  const contenedorRef = useRef<HTMLDivElement | null>(null);
  const [falla, setFalla] = useState(false);
  const [intento, setIntento] = useState(0);
  const idTitulo = useId();
  const { lugares, sinUbicacion } = useMemo(() => lugaresDelDia(items), [items]);
  const nota = notaSinUbicacion(sinUbicacion, items.length);

  useEffect(() => {
    const contenedor = contenedorRef.current;
    if (!contenedor || lugares.length === 0) return;
    let mapa: MapaMapLibre | null = null;
    let cancelado = false;
    const fallar = () => {
      mapa?.remove();
      mapa = null;
      if (!cancelado) setFalla(true);
    };

    async function montar(contenedor: HTMLDivElement) {
      try {
        const maplibre = await import("maplibre-gl");
        if (cancelado) return;
        // El bundle de Next no deja el worker junto al módulo de MapLibre: se publica como recurso estático.
        maplibre.setWorkerUrl(new URL("maplibre-gl/dist/maplibre-gl-worker.mjs", import.meta.url).href);
        const limites = new maplibre.LngLatBounds();
        for (const lugar of lugares) limites.extend(lugar.lngLat);
        mapa = new maplibre.Map({
          container: contenedor,
          style: {
            version: 8,
            sources: { [FUENTE]: { type: "raster", tiles: [TESELAS], tileSize: 256, attribution: ATRIBUCION } },
            layers: [{ id: FUENTE, type: "raster", source: FUENTE }],
          },
          bounds: limites,
          fitBoundsOptions: { padding: 48, maxZoom: 15 },
          cooperativeGestures: true, // en el teléfono, un dedo sigue desplazando la página
          locale: textosDelMapa(dia),
        });
        // Si no llega ninguna tesela (sin conexión o proveedor caído), un mapa gris no sirve: se avisa.
        let hayTeselas = false;
        mapa.on("sourcedata", (e) => {
          if (e.sourceId === FUENTE && e.tile) hayTeselas = true;
        });
        mapa.on("error", () => {
          if (!hayTeselas) fallar();
        });
        mapa.addControl(new maplibre.NavigationControl({ showCompass: false }), "top-right");
        for (const lugar of lugares) {
          // El popup va después de addTo: addTo quita el listener de teclado que deja setPopup.
          new maplibre.Marker({ element: elementoDelMarcador(lugar) })
            .setLngLat(lugar.lngLat)
            .addTo(mapa)
            .setPopup(new maplibre.Popup({ offset: 18 }).setDOMContent(contenidoDelPopup(lugar)));
        }
      } catch {
        fallar(); // por ejemplo, un navegador sin WebGL
      }
    }

    void montar(contenedor);
    return () => {
      cancelado = true;
      mapa?.remove();
    };
  }, [lugares, dia, intento]);

  const reintentar = () => {
    setFalla(false);
    setIntento((n) => n + 1);
  };

  return (
    <section className={estilos.contenedor} aria-labelledby={idTitulo}>
      <div className={estilos.cabecera}>
        <h3 id={idTitulo} className={estilos.titulo}>
          Lugares del día {dia}
        </h3>
        {lugares.length && !falla ? (
          <ul className={estilos.leyenda}>
            <li>
              <span className={estilos.punto} aria-hidden="true" /> Actividades y comidas
            </li>
            <li>
              <span className={`${estilos.punto} ${estilos.puntoAlojamiento}`} aria-hidden="true" /> Alojamiento
            </li>
            <li>
              <span className={`${estilos.punto} ${estilos.puntoPaquete}`} aria-hidden="true" /> Paquetes y tours (SERNATUR)
            </li>
          </ul>
        ) : null}
      </div>
      {nota ? <p className={estilos.nota}>{nota}</p> : null}
      {lugares.length === 0 ? null : falla ? (
        <AvisoDeError
          mensaje="No pudimos cargar el mapa. Revisa tu conexión: los lugares del día siguen en la lista de arriba."
          onReintentar={reintentar}
        />
      ) : (
        <div ref={contenedorRef} className={estilos.mapa} />
      )}
    </section>
  );
}
