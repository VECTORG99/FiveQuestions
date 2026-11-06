// @vitest-environment node
import { describe, expect, it } from "vitest";

import { crearCliente, ErrorDeApi, MENSAJE_GENERICO, MENSAJE_SIN_CONEXION } from "./cliente";
import type { RespuestasEntrada } from "./esquema";

/**
 * Unidades de #33: arma los pedidos según el contrato y traduce los errores a mensajes en español (ERR-01).
 * El `fetch` es un doble de prueba; el flujo contra la API real lo cubren los e2e de #36.
 */

type Llamada = { url: string; init: RequestInit };

function clienteQueResponde(respuesta: () => Response) {
  const llamadas: Llamada[] = [];
  const cliente = crearCliente({
    urlBase: "http://api.prueba",
    fetch: async (url, init) => {
      llamadas.push({ url: String(url), init: init ?? {} });
      return respuesta();
    },
  });
  return { cliente, llamadas };
}

function json(cuerpo: unknown, estado = 200): Response {
  return new Response(JSON.stringify(cuerpo), { status: estado, headers: { "Content-Type": "application/json" } });
}

const RESPUESTAS: RespuestasEntrada = {
  duracion: "2-dias",
  p1: "dos-personas",
  p2: "150000-a-400000",
  p3: "naturaleza",
  p4: "ninguna",
  p5: "descansar",
  consentimiento_salud: true,
};

describe("cliente de la API", () => {
  it("crea el perfil con un POST JSON y sin token", async () => {
    const { cliente, llamadas } = clienteQueResponde(() => json({ id: "p1", token: "t" }, 201));

    await expect(cliente.crearPerfil(RESPUESTAS)).resolves.toEqual({ id: "p1", token: "t" });

    const [{ url, init }] = llamadas as [Llamada];
    expect(url).toBe("http://api.prueba/api/v1/perfiles");
    expect(init.method).toBe("POST");
    expect(init.headers).toEqual({ Accept: "application/json", "Content-Type": "application/json" });
    expect(JSON.parse(String(init.body))).toEqual(RESPUESTAS);
    expect(init.cache).toBe("no-store");
  });

  it("envía el token como Bearer y codifica los parámetros de ruta", async () => {
    const { cliente, llamadas } = clienteQueResponde(() => json({}, 201));

    await cliente.generarItinerario("perfil/raro", "secreto");

    const [{ url, init }] = llamadas as [Llamada];
    expect(url).toBe("http://api.prueba/api/v1/perfiles/perfil%2Fraro/itinerarios");
    expect(init.method).toBe("POST");
    expect(init.body).toBeUndefined();
    expect(init.headers).toEqual({ Accept: "application/json", Authorization: "Bearer secreto" });
  });

  it("entrega el 422 con el mensaje y los detalles en español de la API", async () => {
    const cuerpo = {
      error: {
        codigo: "respuestas_invalidas",
        mensaje: "Revisa tus respuestas para continuar.",
        detalles: [{ campo: "p1", mensaje: "Elige una opción para continuar." }],
      },
    };
    const { cliente } = clienteQueResponde(() => json(cuerpo, 422));

    const error = await cliente.crearPerfil(RESPUESTAS).catch((e: unknown) => e);

    expect(error).toBeInstanceOf(ErrorDeApi);
    expect(error).toMatchObject({
      estado: 422,
      codigo: "respuestas_invalidas",
      message: "Revisa tus respuestas para continuar.",
      detalles: [{ campo: "p1", mensaje: "Elige una opción para continuar." }],
    });
  });

  it.each([
    [404, "No encontramos lo que buscas. Puede que el enlace ya no exista."],
    [500, MENSAJE_GENERICO],
    [502, MENSAJE_GENERICO],
  ])("sin cuerpo de error, el %i se explica en español", async (estado, mensaje) => {
    const { cliente } = clienteQueResponde(() => new Response("<html>Bad Gateway</html>", { status: estado }));

    const error = await cliente.leerItinerario("i", "t").catch((e: unknown) => e);

    expect(error).toMatchObject({ estado, codigo: "error_inesperado", message: mensaje });
  });

  it("guarda el identificador de la solicitud que la API pone en el error, para soporte (#38)", async () => {
    const cuerpo = {
      error: {
        codigo: "error_interno",
        mensaje: "Tuvimos un problema inesperado. Intenta de nuevo en unos minutos.",
        detalles: [],
        id_solicitud: "4b2da47359a444e3",
      },
    };
    const { cliente } = clienteQueResponde(() => json(cuerpo, 500));

    const error = await cliente.leerItinerario("i", "t").catch((e: unknown) => e);

    expect(error).toMatchObject({ estado: 500, codigo: "error_interno", idSolicitud: "4b2da47359a444e3" });
  });

  it("sin cuerpo de error, toma el identificador de la cabecera X-Request-ID si es seguro", async () => {
    const conCabecera = (valor: string) => () =>
      new Response("<html>Bad Gateway</html>", { status: 502, headers: { "X-Request-ID": valor } });

    const seguro = await clienteQueResponde(conCabecera("proxy-1"))
      .cliente.leerItinerario("i", "t")
      .catch((e: unknown) => e);
    const inseguro = await clienteQueResponde(conCabecera("<script>"))
      .cliente.leerItinerario("i", "t")
      .catch((e: unknown) => e);
    const sinCabecera = await clienteQueResponde(() => new Response("", { status: 502 }))
      .cliente.leerItinerario("i", "t")
      .catch((e: unknown) => e);

    expect(seguro).toMatchObject({ estado: 502, idSolicitud: "proxy-1" });
    expect(inseguro).toMatchObject({ estado: 502, idSolicitud: null });
    expect(sinCabecera).toMatchObject({ estado: 502, idSolicitud: null });
  });

  it("sin conexión, explica que no pudo conectarse", async () => {
    const cliente = crearCliente({
      urlBase: "http://api.prueba",
      fetch: async () => {
        throw new TypeError("fetch failed");
      },
    });

    const error = await cliente.cuestionario().catch((e: unknown) => e);

    expect(error).toMatchObject({ estado: 0, codigo: "sin_conexion", message: MENSAJE_SIN_CONEXION });
  });
});
