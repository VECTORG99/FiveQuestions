import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import type { ItemSalida } from "@/api/esquema";
import { ITINERARIO } from "@/pruebas/datos";

import { descripcionDelLugar, ETIQUETA_DE_FRANJA, lugaresDelDia, MapaItinerario, notaSinUbicacion } from "./MapaItinerario";

const [mercado, almuerzo, hostal] = ITINERARIO.dias[0]!.items as [ItemSalida, ItemSalida, ItemSalida];

/** Un ítem guardado antes de #77, cuando el itinerario no copiaba las coordenadas del catálogo. */
const sinUbicacion = (item: ItemSalida): ItemSalida => ({
  ...item,
  servicio: { ...item.servicio, latitud: null, longitud: null },
});

describe("lugares del día", () => {
  it("agrupa en un solo lugar los ítems con las mismas coordenadas, como [longitud, latitud]", () => {
    const { lugares, sinUbicacion: faltan } = lugaresDelDia([mercado, almuerzo, hostal]);

    expect(faltan).toBe(0);
    expect(lugares.map((l) => [l.lngLat, l.items.map((i) => i.servicio.id)])).toEqual([
      [[-73.2475, -39.8137], ["mercado", "costanera"]],
      [[-73.2458, -39.8142], ["hostal"]],
    ]);
  });

  it("no inventa ubicaciones: los ítems sin coordenadas solo se cuentan", () => {
    const { lugares, sinUbicacion: faltan } = lugaresDelDia([sinUbicacion(mercado), hostal]);

    expect(lugares.map((l) => l.items.map((i) => i.servicio.id))).toEqual([["hostal"]]);
    expect(faltan).toBe(1);
  });

  it("nombra cada marcador con lugar, franja y hora, y cuántos son si se agrupan", () => {
    const [juntos, solo] = lugaresDelDia([mercado, almuerzo, hostal]).lugares;

    expect(descripcionDelLugar(juntos!)).toBe(
      "2 lugares: Mercado Fluvial (Mañana, 10:00); Almuerzo en la costanera (Almuerzo, 13:00)",
    );
    expect(descripcionDelLugar(solo!)).toBe("Hostal del río (Alojamiento, 19:00)");
  });

  it("escribe las franjas en español, con eñe", () => {
    expect(ETIQUETA_DE_FRANJA).toEqual({
      manana: "Mañana",
      almuerzo: "Almuerzo",
      tarde: "Tarde",
      alojamiento: "Alojamiento",
    });
  });

  it("dice cuántos lugares no aparecen en el mapa", () => {
    expect(notaSinUbicacion(0, 3)).toBeNull();
    expect(notaSinUbicacion(1, 3)).toBe("1 lugar de este día no tiene ubicación y no aparece en el mapa.");
    expect(notaSinUbicacion(2, 3)).toBe("2 lugares de este día no tienen ubicación y no aparecen en el mapa.");
    expect(notaSinUbicacion(3, 3)).toBe("Los lugares de este día no tienen ubicación para mostrarlos en el mapa.");
  });
});

describe("mapa del día", () => {
  it("si el navegador no puede dibujar el mapa, lo dice y ofrece reintentar sin romper la página", async () => {
    render(<MapaItinerario items={[mercado, almuerzo, hostal]} dia={1} />);

    expect(screen.getByRole("region", { name: "Lugares del día 1" })).toBeInTheDocument();
    // jsdom no tiene WebGL, como un navegador que lo tiene desactivado.
    expect(await screen.findByRole("alert", {}, { timeout: 15_000 })).toHaveTextContent(
      "No pudimos cargar el mapa. Revisa tu conexión: los lugares del día siguen en la lista de arriba.",
    );
    expect(screen.getByRole("button", { name: "Reintentar" })).toBeInTheDocument();
  });

  it("sin coordenadas no intenta dibujar el mapa y lo explica", () => {
    render(<MapaItinerario items={[sinUbicacion(mercado), sinUbicacion(hostal)]} dia={2} />);

    expect(
      screen.getByText("Los lugares de este día no tienen ubicación para mostrarlos en el mapa."),
    ).toBeInTheDocument();
    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
    expect(screen.queryByRole("list")).not.toBeInTheDocument(); // sin leyenda: no hay marcadores
  });
});
