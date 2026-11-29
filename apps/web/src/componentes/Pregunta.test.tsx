import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import type { PreguntaSalida } from "@/api/esquema";
import { SIN_RESPUESTAS, type Respuestas } from "@/estado/respuestas";

import { Pregunta, type PropiedadesDePregunta } from "./Pregunta";

// Misma forma que entrega GET /api/v1/cuestionario; el flujo contra la API real lo prueban los e2e (#36).
const P4: PreguntaSalida = {
  id: "p4",
  etiqueta: "Pregunta 4 de 5",
  titulo: "¿Alguien del grupo necesita cuidados de salud?",
  ayuda: "Si hay más de una, elige la que más limita lo que pueden hacer.",
  aviso: "Solo usamos esta respuesta para dejar fuera actividades y comidas que no les convienen.",
  consentimiento: "Acepto que ViajaTú guarde esta respuesta cifrada.",
  alternativas: [
    { id: "ninguna", texto: "No, nadie" },
    {
      id: "alergia-alimentaria",
      texto: "Alergia alimentaria",
      detalle: "Por ejemplo, al gluten o a los mariscos",
      complemento: {
        id: "alergenos",
        titulo: "¿A qué alimentos son alérgicos?",
        ayuda: "Marca todos los que correspondan.",
        alternativas: [
          { id: "gluten", texto: "Gluten" },
          { id: "leche", texto: "Leche" },
        ],
      },
    },
    { id: "prefiero-no-decirlo", texto: "Prefiero no decirlo" },
  ],
};

function mostrar(respuestas: Respuestas, cambios: Partial<PropiedadesDePregunta> = {}) {
  const props: PropiedadesDePregunta = {
    pregunta: P4,
    paso: "p4",
    numero: 4,
    total: 5,
    respuestas,
    textoContinuar: "Continuar",
    onResponder: vi.fn(),
    onAlergenos: vi.fn(),
    onConsentimiento: vi.fn(),
    onContinuar: vi.fn(),
    onVolver: vi.fn(),
    ...cambios,
  };
  render(<Pregunta {...props} />);
  return props;
}

describe("pregunta del cuestionario", () => {
  it("es un grupo de radios con el título como nombre, la ayuda, el aviso y el avance", () => {
    mostrar(SIN_RESPUESTAS);

    const grupo = screen.getByRole("group", { name: P4.titulo });
    expect(grupo).toHaveAccessibleDescription(P4.ayuda);
    expect(screen.getAllByRole("radio").map((r) => r.getAttribute("value"))).toEqual([
      "ninguna",
      "alergia-alimentaria",
      "prefiero-no-decirlo",
    ]);
    expect(screen.getByText(P4.aviso!)).toBeInTheDocument();
    expect(screen.getByRole("progressbar", { name: "Avance del cuestionario" })).toHaveAttribute("aria-valuenow", "4");
    expect(screen.getByRole("heading", { level: 1, name: P4.titulo })).toHaveFocus();
  });

  it("deja Continuar desactivado hasta elegir, con el texto del prototipo", () => {
    const props = mostrar(SIN_RESPUESTAS);

    const continuar = screen.getByRole("button", { name: "Continuar" });
    expect(continuar).toBeDisabled();
    expect(continuar).toHaveAccessibleDescription("Elige una opción para continuar");
    fireEvent.click(screen.getByRole("radio", { name: /No, nadie/ }));
    expect(props.onResponder).toHaveBeenCalledWith("ninguna");
  });

  it("con alergia pide los alimentos y el consentimiento antes de continuar", () => {
    const props = mostrar({ ...SIN_RESPUESTAS, p4: "alergia-alimentaria" });
    // La prueba mira el caso «con alérgenos marcados» con props nuevas, como haría el padre al actualizar el estado.

    expect(screen.getByRole("group", { name: "¿A qué alimentos son alérgicos?" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Continuar" })).toHaveAccessibleDescription(
      "Marca al menos un alimento para continuar",
    );
    fireEvent.click(screen.getByRole("checkbox", { name: "Gluten" }));
    expect(props.onAlergenos).toHaveBeenCalledWith(["gluten"]);
    fireEvent.click(screen.getByRole("checkbox", { name: P4.consentimiento! }));
    expect(props.onConsentimiento).toHaveBeenCalledWith(true);
  });

  it("con alérgenos pero sin consentir, el botón sigue desactivado y lo dice", () => {
    mostrar({ ...SIN_RESPUESTAS, p4: "alergia-alimentaria", alergenos: ["gluten"] });

    expect(screen.getByRole("button", { name: "Continuar" })).toHaveAccessibleDescription(
      "Marca la casilla de consentimiento para continuar",
    );
  });

  it("con todo respondido continúa al enviar el formulario", () => {
    const props = mostrar({
      ...SIN_RESPUESTAS,
      p4: "alergia-alimentaria",
      alergenos: ["gluten"],
      consentimiento_salud: true,
    });

    fireEvent.click(screen.getByRole("button", { name: "Continuar" }));

    expect(props.onContinuar).toHaveBeenCalledOnce();
    expect(screen.getByRole("checkbox", { name: "Gluten" })).toBeChecked();
  });

  it("con «Prefiero no decirlo» no muestra la casilla de consentimiento", () => {
    mostrar({ ...SIN_RESPUESTAS, p4: "prefiero-no-decirlo" });

    expect(screen.queryByRole("checkbox")).not.toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Continuar" })).toBeEnabled();
  });

  it("en «Antes de empezar» no muestra avance y vuelve con la flecha", () => {
    const props = mostrar(SIN_RESPUESTAS, {
      paso: "duracion",
      numero: null,
      pregunta: {
        ...P4,
        id: "duracion",
        etiqueta: "Antes de empezar",
        aviso: null,
        consentimiento: null,
      },
    });

    expect(screen.queryByRole("progressbar")).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Volver" }));
    expect(props.onVolver).toHaveBeenCalledOnce();
  });

  it("en la duración muestra las alternativas con letra y los radios conservan su nombre (#92)", () => {
    const textos = ["1 día", "2 días", "3 días", "4 días", "5+ días"];
    const ids = ["1-dia", "2-dias", "3-dias", "4-dias", "5-o-mas-dias"];
    const duracion: PreguntaSalida = {
      id: "duracion",
      etiqueta: "Antes de empezar",
      titulo: "¿Cuántos días vas a estar en Valdivia?",
      ayuda: "Así sabemos cuántos días planificar.",
      alternativas: ids.map((id, i) => ({ id, texto: textos[i] ?? id })),
    };

    const { container } = render(
      <Pregunta
        pregunta={duracion}
        paso="duracion"
        numero={null}
        total={5}
        respuestas={SIN_RESPUESTAS}
        textoContinuar="Continuar"
        onResponder={vi.fn()}
        onAlergenos={vi.fn()}
        onConsentimiento={vi.fn()}
        onContinuar={vi.fn()}
        onVolver={vi.fn()}
      />,
    );

    const letras = [...container.querySelectorAll("label > span[aria-hidden='true']")].map((s) => s.textContent);
    expect(letras).toEqual(["A", "B", "C", "D", "E"]);
    for (const texto of textos) expect(screen.getByRole("radio", { name: texto })).toBeInTheDocument();
  });
});
