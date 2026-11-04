"use client";

import { useEffect, useRef, useState } from "react";
import type { ItemSalida } from "@/api/esquema";
import estilos from "./MapaItinerario.module.css";
import "maplibre-gl/dist/maplibre-gl.css";

/**
 * Coordenadas de referencia para las zonas de Valdivia (latitud, longitud).
 * Usadas como respaldo en caso de que un servicio no incluya georreferenciación exacta.
 */
export const COORDENADAS_ZONA: Record<string, [number, number]> = {
  Centro: [-39.8142, -73.2458],
  "Isla Teja": [-39.8085, -73.253],
  Costanera: [-39.813, -73.248],
  Niebla: [-39.866, -73.396],
  Torobayo: [-39.831, -73.284],
  Punucapa: [-39.735, -73.315],
  "Costa y Bosque": [-39.7, -73.326],
};

/**
 * Retorna [longitud, latitud] compatible con MapLibre / GeoJSON.
 */
export function obtenerCoordenadas(item: ItemSalida): [number, number] | null {
  const { latitud, longitud, zona } = item.servicio;
  if (latitud != null && longitud != null && (latitud !== 0 || longitud !== 0)) {
    return [longitud, latitud];
  }
  const porZona = COORDENADAS_ZONA[zona];
  if (porZona) {
    return [porZona[1], porZona[0]];
  }
  return null;
}

interface MapaItinerarioProps {
  items: ItemSalida[];
  dia?: number;
}

export function MapaItinerario({ items, dia }: MapaItinerarioProps) {
  const contenedorRef = useRef<HTMLDivElement | null>(null);
  const [errorCarga, setErrorCarga] = useState(false);
  const [cargado, setCargado] = useState(false);

  useEffect(() => {
    let mapa: import("maplibre-gl").Map | null = null;
    let cancelado = false;

    async function montarMapa() {
      if (!contenedorRef.current) return;
      try {
        const { Map, NavigationControl, LngLatBounds, Popup, Marker } = await import("maplibre-gl");
        if (cancelado || !contenedorRef.current) return;

        // Estilo libre y abierto utilizando OpenStreetMap estándar
        const mapaInstancia = new Map({
          container: contenedorRef.current,
          style: {
            version: 8,
            sources: {
              "osm-tiles": {
                type: "raster",
                tiles: ["https://tile.openstreetmap.org/{z}/{x}/{y}.png"],
                tileSize: 256,
                attribution:
                  '&copy; <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener noreferrer">OpenStreetMap</a> contributors',
              },
            },
            layers: [
              {
                id: "osm-layer",
                type: "raster",
                source: "osm-tiles",
                minzoom: 0,
                maxzoom: 19,
              },
            ],
          },
          center: [-73.2458, -39.8142], // Valdivia [lng, lat]
          zoom: 12,
        });

        mapa = mapaInstancia;
        mapaInstancia.addControl(new NavigationControl({ showCompass: false }), "top-right");

        const bounds = new LngLatBounds();
        let hayMarcadores = false;

        items.forEach((item) => {
          const coords = obtenerCoordenadas(item);
          if (coords) {
            hayMarcadores = true;
            bounds.extend(coords);

            const esAlojamiento = item.franja === "alojamiento";
            const color = esAlojamiento ? "#e07a5f" : "#00796f";
            const franjaTexto = item.franja.charAt(0).toUpperCase() + item.franja.slice(1);

            const contenidoPopup = document.createElement("div");
            contenidoPopup.style.fontFamily = "inherit";
            contenidoPopup.style.fontSize = "14px";
            contenidoPopup.style.padding = "4px";

            const etiquetaFranja = document.createElement("p");
            etiquetaFranja.style.margin = "0 0 4px";
            etiquetaFranja.style.fontWeight = "bold";
            etiquetaFranja.style.color = color;
            etiquetaFranja.style.fontSize = "12px";
            etiquetaFranja.textContent = `${franjaTexto} · ${item.hora}`;
            contenidoPopup.appendChild(etiquetaFranja);

            const titulo = document.createElement("h4");
            titulo.style.margin = "0 0 6px";
            titulo.style.fontSize = "15px";
            titulo.textContent = item.servicio.nombre;
            contenidoPopup.appendChild(titulo);

            const zona = document.createElement("p");
            zona.style.margin = "0";
            zona.style.fontSize = "13px";
            zona.style.color = "#475569";
            zona.textContent = `Zona: ${item.servicio.zona}`;
            contenidoPopup.appendChild(zona);

            const popup = new Popup({ offset: 25 }).setDOMContent(contenidoPopup);

            new Marker({ color }).setLngLat(coords).setPopup(popup).addTo(mapaInstancia);
          }
        });

        if (hayMarcadores) {
          mapaInstancia.fitBounds(bounds, { padding: 50, maxZoom: 14 });
        }

        setCargado(true);
      } catch (err) {
        console.error("Error al iniciar el mapa MapLibre:", err);
        setErrorCarga(true);
      }
    }

    montarMapa();

    return () => {
      cancelado = true;
      if (mapa) {
        mapa.remove();
      }
    };
  }, [items]);

  return (
    <section className={estilos.contenedorMapa} aria-label={`Mapa de ubicaciones${dia ? ` del Día ${dia}` : ""}`}>
      <div className={estilos.cabeceraMapa}>
        <h3 className={estilos.tituloMapa}>
          Ubicaciones recomendadas {dia ? `(Día ${dia})` : ""}
        </h3>
        <div className={estilos.leyenda} aria-label="Leyenda del mapa">
          <span className={estilos.leyendaItem}>
            <span className={estilos.puntoActividad} aria-hidden="true" /> Actividad / Gastronomía
          </span>
          <span className={estilos.leyendaItem}>
            <span className={estilos.puntoAlojamiento} aria-hidden="true" /> Alojamiento
          </span>
        </div>
      </div>

      {errorCarga ? (
        <div className={estilos.errorFallback}>
          <p>No se pudo cargar el mapa interactivo. Puedes consultar las direcciones y zonas en la lista de actividades.</p>
        </div>
      ) : (
        <div ref={contenedorRef} className={estilos.mapa} data-testid="mapa-contenedor" tabIndex={0} aria-label="Mapa interactivo de Valdivia" />
      )}
    </section>
  );
}
