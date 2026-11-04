import { fireEvent, render, screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { ITINERARIO, PERFIL, PREGUNTAS } from "@/pruebas/datos";

import { VistaDeItinerario } from "./Itinerario";

function mostrar(cambios: Partial<typeof ITINERARIO> = {}) {
  render(<VistaDeItinerario itinerario={{ ...ITINERARIO, ...cambios }} perfil={PERFIL} preguntas={PREGUNTAS} />);
}

describe("itinerario", () => {
  it("muestra días, personas, chips y el total frente al máximo con datos de la API", () => {
    mostrar();

    expect(screen.getByRole("heading", { level: 1, name: "Tu viaje a Valdivia" })).toBeInTheDocument();
    expect(screen.getByText("2 días, 2 personas")).toBeInTheDocument();
    const chips = within(screen.getByRole("list", { name: "Tus respuestas" })).getAllByRole("listitem");
    expect(chips.map((c) => c.textContent)).toEqual([
      "Naturaleza",
      "Sin gluten",
      "Descansar",
      "Entre $150.000 y $400.000",
    ]);
    expect(screen.getByText("$136.000")).toBeInTheDocument();
    expect(screen.getByText("Dentro de tu presupuesto")).toBeInTheDocument();
    expect(screen.getByText("Máximo $400.000 para 2 personas")).toBeInTheDocument();
    expect(screen.getByText(/pide la opción sin gluten, informada por cada local/)).toBeInTheDocument();
  });

  it("muestra cada ítem del día con hora, precio o «Sin costo», título, descripción y «Por qué»", () => {
    mostrar();

    const panel = screen.getByRole("tabpanel", { name: "Día 1" });
    const tarjetas = within(panel).getAllByRole("article");
    expect(tarjetas).toHaveLength(3);
    expect(tarjetas[0]).toHaveTextContent("10:00");
    expect(tarjetas[0]).toHaveTextContent("Sin costo");
    expect(within(tarjetas[1]!).getByRole("heading", { level: 3 })).toHaveTextContent("Almuerzo en la costanera");
    expect(tarjetas[1]).toHaveTextContent("$36.000");
    expect(tarjetas[1]).toHaveTextContent("Pide la opción sin gluten.");
    expect(tarjetas[1]).toHaveTextContent("Por qué: Queda en Centro.");
    expect(tarjetas[2]).toHaveTextContent("$100.000 la noche");
    expect(tarjetas[0]).toHaveTextContent("Servicio de ejemplo");
    expect(tarjetas[2]).not.toHaveTextContent("Servicio de ejemplo"); // servicio real, sin marca
  });

  it("muestra y oculta el mapa del día con «Ver mapa»", () => {
    mostrar();

    const boton = screen.getByRole("button", { name: "Ver mapa" });
    expect(boton).toHaveAttribute("aria-expanded", "false");
    expect(screen.queryByRole("region", { name: "Lugares del día 1" })).not.toBeInTheDocument();

    fireEvent.click(boton);
    expect(boton).toHaveAttribute("aria-expanded", "true");
    expect(boton).toHaveTextContent("Ocultar mapa");
    expect(screen.getByRole("region", { name: "Lugares del día 1" })).toBeInTheDocument();

    fireEvent.click(boton);
    expect(screen.queryByRole("region", { name: "Lugares del día 1" })).not.toBeInTheDocument();
  });

  it("cambia de día con las pestañas, también con las flechas", () => {
    mostrar();

    const [dia1, dia2] = screen.getAllByRole("tab");
    expect(dia1).toHaveAttribute("aria-selected", "true");
    fireEvent.keyDown(dia1!, { key: "ArrowRight" });
    expect(dia2).toHaveAttribute("aria-selected", "true");
    expect(dia2).toHaveFocus();
    fireEvent.keyDown(dia2!, { key: "ArrowLeft" }); // y vuelve con la flecha izquierda
    expect(dia1).toHaveAttribute("aria-selected", "true");
    expect(dia1).toHaveFocus();
    fireEvent.keyDown(dia1!, { key: "End" });
    expect(dia2).toHaveAttribute("aria-selected", "true");
    expect(screen.getByRole("tabpanel", { name: "Día 2" })).toHaveTextContent(
      "Este día no tiene actividades que cumplan todas tus respuestas.",
    );
    fireEvent.keyDown(dia2!, { key: "Home" });
    expect(dia1).toHaveAttribute("aria-selected", "true");
    expect(screen.getByRole("tabpanel", { name: "Día 1" })).toBeInTheDocument();
  });

  it("avisa cuando el itinerario quedó desactualizado y ofrece armar uno nuevo", () => {
    mostrar({ estado: "desactualizado", avisos: ["No encontramos opciones para la tarde del día 2."] });

    expect(screen.getByRole("status")).toHaveTextContent("Cambiaste tus respuestas después de armar este itinerario.");
    expect(screen.getByRole("link", { name: "Armar uno nuevo" })).toHaveAttribute("href", "/generando");
    expect(screen.getByText("No encontramos opciones para la tarde del día 2.")).toBeInTheDocument();
    expect(screen.getAllByRole("link", { name: "Cambiar respuestas" })[0]).toHaveAttribute("href", "/resumen");
  });
});
