import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { desdeElPerfil } from "@/estado/respuestas";
import { PERFIL, PREGUNTAS } from "@/pruebas/datos";

import { ListaDeRespuestas } from "./Resumen";

describe("resumen", () => {
  it("muestra cada respuesta con su texto y un enlace «Cambiar» a su pregunta", () => {
    render(
      <ListaDeRespuestas
        preguntas={PREGUNTAS}
        respuestas={desdeElPerfil({ ...PERFIL.respuestas, alergenos: ["gluten", "leche"] })}
      />,
    );

    const valores = screen.getAllByRole("definition").filter((dd) => !dd.querySelector("a"));
    expect(valores.map((v) => v.textContent)).toEqual([
      "2 días",
      "Dos personas",
      "Entre $150.000 y $400.000",
      "Naturaleza",
      "Alergia alimentaria: gluten y leche",
      "Descansar",
    ]);
    const enlaces = screen.getAllByRole("link");
    expect(enlaces.map((e) => e.getAttribute("href"))).toEqual([
      "/preguntas?paso=duracion&volver=resumen",
      "/preguntas?paso=p1&volver=resumen",
      "/preguntas?paso=p2&volver=resumen",
      "/preguntas?paso=p3&volver=resumen",
      "/preguntas?paso=p4&volver=resumen",
      "/preguntas?paso=p5&volver=resumen",
    ]);
  });
});
