/**
 * Cliente de la API real (#33). Los tipos vienen de `esquema.ts`, generado desde el contrato OpenAPI: si el contrato
 * cambia, este archivo deja de compilar hasta que se adapte.
 *
 * Los errores llegan como `ErrorDeApi`, con un mensaje en español para el turista (ERR-01). Si la API entrega su
 * propio mensaje, se usa ese; si no, uno según el estado. Nunca se muestra el detalle técnico.
 */

import { urlApi } from "@/lib/config";

import {
  OPERACIONES,
  type DetalleError,
  type ItinerarioSalida,
  type Operaciones,
  type PerfilCreadoSalida,
  type PerfilEditadoSalida,
  type PerfilSalida,
  type RespuestasEntrada,
  type CuestionarioSalida,
} from "./esquema";

export type NombreDeOperacion = keyof Operaciones;

export const MENSAJE_SIN_CONEXION =
  "No pudimos conectarnos con FiveQuestions. Revisa tu conexión e inténtalo de nuevo.";
export const MENSAJE_GENERICO = "Algo salió mal de nuestro lado. Inténtalo de nuevo en unos minutos.";

const MENSAJES_POR_ESTADO: Readonly<Record<number, string>> = {
  401: "Necesitamos tu perfil de viaje para continuar. Vuelve a responder las preguntas.",
  403: "Este perfil de viaje no corresponde a tu sesión. Vuelve a responder las preguntas.",
  404: "No encontramos lo que buscas. Puede que el enlace ya no exista.",
  422: "Revisa tus respuestas para continuar.",
};

export class ErrorDeApi extends Error {
  readonly estado: number;
  readonly codigo: string;
  readonly detalles: readonly DetalleError[];
  /** El `X-Request-ID` de la solicitud: con él, soporte la encuentra en los logs de la API (ERR-02). */
  readonly idSolicitud: string | null;

  constructor(
    estado: number,
    codigo: string,
    mensaje: string,
    detalles: readonly DetalleError[] = [],
    idSolicitud: string | null = null,
  ) {
    super(mensaje);
    this.name = "ErrorDeApi";
    this.estado = estado;
    this.codigo = codigo;
    this.detalles = detalles;
    this.idSolicitud = idSolicitud;
  }
}

// El mismo patrón que acepta la API: lo que no calce (por ejemplo, de un proxy intermedio) no se muestra.
const ID_SOLICITUD_SEGURO = /^[A-Za-z0-9._-]{1,64}$/;

function idSolicitudSeguro(valor: unknown): string | null {
  return typeof valor === "string" && ID_SOLICITUD_SEGURO.test(valor) ? valor : null;
}

type Pedido<K extends NombreDeOperacion> = {
  parametros: Operaciones[K]["parametros"];
  cuerpo: Operaciones[K]["cuerpo"];
  token: Operaciones[K]["conToken"] extends true ? string : undefined;
};

export type OpcionesDelCliente = {
  /** URL base de la API; por defecto, `NEXT_PUBLIC_API_URL`. */
  urlBase?: string;
  /** Para las pruebas del cliente; el producto usa el `fetch` del navegador. */
  fetch?: typeof fetch;
};

function esCuerpoDeError(
  valor: unknown,
): valor is { error: { codigo: string; mensaje: string; detalles?: DetalleError[]; id_solicitud?: unknown } } {
  if (typeof valor !== "object" || valor === null || !("error" in valor)) return false;
  const error = (valor as { error: unknown }).error;
  const detalles = (error as { detalles?: unknown }).detalles;
  return (
    typeof error === "object" &&
    error !== null &&
    typeof (error as { codigo?: unknown }).codigo === "string" &&
    typeof (error as { mensaje?: unknown }).mensaje === "string" &&
    (detalles === undefined || Array.isArray(detalles))
  );
}

async function errorDesde(respuesta: Response): Promise<ErrorDeApi> {
  let cuerpo: unknown = null;
  try {
    cuerpo = await respuesta.json();
  } catch {
    // sin cuerpo JSON: se usa el mensaje según el estado
  }
  const deLaCabecera = idSolicitudSeguro(respuesta.headers.get("X-Request-ID"));
  if (esCuerpoDeError(cuerpo)) {
    const { codigo, mensaje, detalles = [], id_solicitud } = cuerpo.error;
    return new ErrorDeApi(respuesta.status, codigo, mensaje, detalles, idSolicitudSeguro(id_solicitud) ?? deLaCabecera);
  }
  const mensaje = MENSAJES_POR_ESTADO[respuesta.status] ?? MENSAJE_GENERICO;
  return new ErrorDeApi(respuesta.status, "error_inesperado", mensaje, [], deLaCabecera);
}

function rutaCon(plantilla: string, parametros: Readonly<Record<string, string>>): string {
  return plantilla.replace(/\{(\w+)\}/g, (_, nombre: string) => {
    const valor = parametros[nombre];
    if (valor === undefined) throw new Error(`falta el parámetro de ruta ${nombre}`);
    return encodeURIComponent(valor);
  });
}

export function crearCliente(opciones: OpcionesDelCliente = {}) {
  const urlBase = opciones.urlBase ?? urlApi();
  const pedirA = opciones.fetch ?? ((entrada: RequestInfo | URL, init?: RequestInit) => fetch(entrada, init));

  async function llamar<K extends NombreDeOperacion>(
    nombre: K,
    pedido: Pedido<K>,
  ): Promise<Operaciones[K]["respuesta"]> {
    const operacion = OPERACIONES[nombre];
    const url = `${urlBase}${rutaCon(operacion.ruta, pedido.parametros as Record<string, string>)}`; // fallo de código, no de red
    const encabezados: Record<string, string> = { Accept: "application/json" };
    if (pedido.cuerpo !== undefined) encabezados["Content-Type"] = "application/json";
    if (pedido.token !== undefined) encabezados.Authorization = `Bearer ${pedido.token}`;
    let respuesta: Response;
    try {
      respuesta = await pedirA(url, {
        method: operacion.metodo,
        headers: encabezados,
        body: pedido.cuerpo === undefined ? undefined : JSON.stringify(pedido.cuerpo),
        cache: "no-store",
      });
    } catch {
      throw new ErrorDeApi(0, "sin_conexion", MENSAJE_SIN_CONEXION);
    }
    if (!respuesta.ok) throw await errorDesde(respuesta);
    if (respuesta.status === 204 || !(respuesta.headers.get("content-type") ?? "").includes("json")) {
      return undefined as unknown as Operaciones[K]["respuesta"]; // operaciones sin cuerpo en la respuesta
    }
    return (await respuesta.json()) as Operaciones[K]["respuesta"];
  }

  const sinParametros = {} as Record<string, never>;

  return {
    cuestionario(): Promise<CuestionarioSalida> {
      return llamar("ver_cuestionario", { parametros: sinParametros, cuerpo: undefined, token: undefined });
    },
    crearPerfil(respuestas: RespuestasEntrada): Promise<PerfilCreadoSalida> {
      return llamar("crear_perfil", { parametros: sinParametros, cuerpo: respuestas, token: undefined });
    },
    leerPerfil(perfilId: string, token: string): Promise<PerfilSalida> {
      return llamar("leer_perfil", { parametros: { perfil_id: perfilId }, cuerpo: undefined, token });
    },
    editarRespuestas(perfilId: string, token: string, respuestas: RespuestasEntrada): Promise<PerfilEditadoSalida> {
      return llamar("editar_respuestas", { parametros: { perfil_id: perfilId }, cuerpo: respuestas, token });
    },
    generarItinerario(perfilId: string, token: string): Promise<ItinerarioSalida> {
      return llamar("generar_itinerario", { parametros: { perfil_id: perfilId }, cuerpo: undefined, token });
    },
    leerItinerario(itinerarioId: string, token: string): Promise<ItinerarioSalida> {
      return llamar("leer_itinerario", { parametros: { itinerario_id: itinerarioId }, cuerpo: undefined, token });
    },
  };
}

export type ClienteDeApi = ReturnType<typeof crearCliente>;
