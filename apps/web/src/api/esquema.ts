/*
 * Generado por scripts/generar-api.mts desde docs/api/openapi.json (FiveQuestions API 0.1.0).
 * No se edita a mano: después de cambiar el contrato, corre «npm run api:generar».
 */

/** Alérgenos que el Reglamento Sanitario de los Alimentos obliga a declarar en Chile (#17). */
export type Alergeno = "gluten" | "crustaceos-y-mariscos" | "huevo" | "pescado" | "mani" | "soya" | "leche" | "frutos-secos" | "sulfitos";

export interface AlternativaSalida {
  /** Selección múltiple que se abre al elegir esta alternativa. */
  complemento?: ComplementoSalida | null;
  /** Texto secundario, si la alternativa lo tiene. */
  detalle?: string | null;
  /** Identificador estable de la alternativa: es lo que se envía al crear el perfil. */
  id: string;
  /** Texto principal, tal como lo ve el turista. */
  texto: string;
}

/** Alternativas de P3, «¿Qué les gustaría hacer?». */
export type Categoria = "naturaleza" | "rio-y-navegacion" | "historia-y-cultura" | "comida-y-cerveza";

export interface ComplementoSalida {
  alternativas: OpcionSalida[];
  ayuda: string;
  /** Nombre del campo con que se envía la selección. */
  id: string;
  /** Se puede marcar más de una alternativa. */
  seleccion?: "multiple";
  titulo: string;
}

export interface CuerpoError {
  /** Código estable para que la web decida qué mostrar. */
  codigo: string;
  detalles?: DetalleError[];
  /** Identificador de la solicitud, el mismo de la cabecera `X-Request-ID`. Sirve para que soporte encuentre el error en los logs; no contiene datos del turista. */
  id_solicitud?: string | null;
  /** Mensaje claro para el turista. */
  mensaje: string;
}

export interface CuestionarioSalida {
  /** La duración del viaje y P1 a P5, en el orden en que se preguntan. */
  preguntas: PreguntaSalida[];
}

export interface DetalleError {
  /** Campo con problemas, por ejemplo `p1` o `alergenos`. */
  campo: string;
  /** Qué corregir, en español y sin repetir el valor enviado. */
  mensaje: string;
}

export interface DiaSalida {
  dia: number;
  /** En orden: mañana, almuerzo, tarde y alojamiento de esa noche. */
  items: ItemSalida[];
}

/** Paso previo, «¿Cuántos días vas a estar en Valdivia?». */
export type Duracion = "1-dia" | "2-dias" | "3-dias" | "4-dias" | "5-o-mas-dias";

export interface EstadoServicio {
  base_de_datos: "ok" | "sin_respuesta";
  estado: "ok" | "degradado";
  version: string;
}

export interface ItemSalida {
  /** Costo para todo el grupo, en pesos chilenos. El alojamiento va por noche. */
  costo: number;
  /** El servicio viene de la semilla de ejemplo y no de un catálogo real (#12). */
  es_ejemplo: boolean;
  franja: "manana" | "almuerzo" | "tarde" | "alojamiento";
  hora: string;
  /** Alérgenos que el local ofrece sin ellos y que hay que pedir así (RN-5Q-05). Se derivan de P4: solo los recibe quien tiene el token del perfil. */
  pedir_sin: Alergeno[];
  /** Por qué el motor eligió este ítem, a partir de las respuestas. */
  porque: string[];
  servicio: ServicioSalida;
}

export interface ItinerarioSalida {
  /** Avisos para el turista, por ejemplo si alguna franja quedó vacía (#43). */
  avisos: string[];
  /** Suma de los ítems para todo el grupo, en pesos chilenos. */
  costo_total: number;
  creado_en: string;
  dias: DiaSalida[];
  estado: "vigente" | "desactualizado";
  id: string;
  /** Quién armó el plan; ambos pasan el mismo validador. */
  origen: "heuristico" | "llm";
  perfil_id: string;
  /** Versión del perfil con que se generó. */
  perfil_version: number;
  /** Tope del grupo que usó el motor, en pesos chilenos (#16). */
  presupuesto: number;
  version_motor: string;
  version_pesos: string;
  /** Versión del prompt, si participó el LLM (#29). */
  version_prompt: string | null;
}

/** Alternativas de P5, «¿Cuál es el motivo principal del viaje?». */
export type Motivo = "descansar" | "aventura" | "familia-con-ninos" | "escapada-en-pareja" | "trabajo-y-tiempo-libre";

export interface OpcionSalida {
  /** Texto secundario, si la alternativa lo tiene. */
  detalle?: string | null;
  /** Identificador estable de la alternativa: es lo que se envía al crear el perfil. */
  id: string;
  /** Texto principal, tal como lo ve el turista. */
  texto: string;
}

export interface PerfilCreadoSalida {
  actualizado_en: string;
  id: string;
  respuestas: RespuestasSalida;
  /** Token anónimo del perfil. Se entrega solo esta vez: guárdalo para leer o editar el perfil y generar itinerarios. Se envía como `Authorization: Bearer <token>`. */
  token: string;
  /** Cada edición con cambios crea una versión nueva y conserva las anteriores. */
  version: number;
}

export interface PerfilEditadoSalida {
  actualizado_en: string;
  /** Las preguntas que cambiaron respecto de la versión anterior, en el orden del cuestionario. Si hay alguna, los itinerarios generados antes quedan desactualizados; si no hay, no se crea versión nueva. */
  cambios: ("duracion" | "p1" | "p2" | "p3" | "p4" | "p5")[];
  id: string;
  respuestas: RespuestasSalida;
  /** Cada edición con cambios crea una versión nueva y conserva las anteriores. */
  version: number;
}

export interface PerfilSalida {
  actualizado_en: string;
  id: string;
  respuestas: RespuestasSalida;
  /** Cada edición con cambios crea una versión nueva y conserva las anteriores. */
  version: number;
}

/** Alternativas de P1, «¿Cuántas personas viajan?». */
export type Personas = "solo-yo" | "dos-personas" | "de-3-a-5" | "6-o-mas";

export interface PreguntaSalida {
  alternativas: AlternativaSalida[];
  /** Aviso que acompaña a la pregunta; solo en P4. */
  aviso?: string | null;
  ayuda: string;
  /** Texto de la casilla de consentimiento; solo en P4. */
  consentimiento?: string | null;
  etiqueta: string;
  /** `duracion` o `p1` a `p5`. */
  id: string;
  /** Siempre una sola alternativa (RN-5Q-01). */
  seleccion?: "unica";
  titulo: string;
}

/** Alternativas de P2, «¿Cuánto quieren gastar en total?»: todo el grupo, sin el viaje hasta Valdivia. */
export type Presupuesto = "hasta-150000" | "150000-a-400000" | "400000-a-800000" | "mas-de-800000";

export interface RespuestaError {
  error: CuerpoError;
}

/** Respuestas del turista. Todas son obligatorias; si falta alguna, la API responde 422 y dice cuál. */
export interface RespuestasEntrada {
  /** Solo con P4 `alergia-alimentaria`: uno o más alérgenos. */
  alergenos?: Alergeno[];
  /** Casilla de consentimiento de P4. Obligatoria salvo con `prefiero-no-decirlo`. */
  consentimiento_salud?: boolean;
  /** Días del viaje. */
  duracion?: Duracion | null;
  /** P1: cuántas personas viajan. */
  p1?: Personas | null;
  /** P2: presupuesto total del grupo, sin el viaje. */
  p2?: Presupuesto | null;
  /** P3: qué les gustaría hacer. */
  p3?: Categoria | null;
  /** P4: cuidados de salud. Se guarda cifrada. */
  p4?: Salud | null;
  /** P5: motivo principal del viaje. */
  p5?: Motivo | null;
}

export interface RespuestasSalida {
  alergenos: Alergeno[];
  duracion: Duracion;
  p1: Personas;
  p2: Presupuesto;
  p3: Categoria;
  /** Solo se entrega a quien tiene el token del perfil. */
  p4: Salud;
  p5: Motivo;
}

/** Alternativas de P4, «¿Alguien del grupo necesita cuidados de salud?». Es un dato sensible: se guarda cifrado. */
export type Salud = "ninguna" | "movilidad-reducida" | "evitar-esfuerzo-intenso" | "alergia-alimentaria" | "prefiero-no-decirlo";

export interface ServicioSalida {
  descripcion: string;
  fuente?: string | null;
  id: string;
  latitud?: number | null;
  longitud?: number | null;
  nombre: string;
  sitio_web?: string | null;
  tipo: TipoServicio;
  zona: string;
}

export type TipoServicio = "actividad" | "alojamiento" | "gastronomia" | "atractivo";

/** Cada operación del contrato: método, ruta, parámetros de ruta, cuerpo, respuesta exitosa y si pide token. */
export interface Operaciones {
  /** Cuestionario: duración del viaje y preguntas P1 a P5 */
  ver_cuestionario: {
    metodo: "GET";
    ruta: "/api/v1/cuestionario";
    parametros: Record<string, never>;
    cuerpo: undefined;
    respuesta: CuestionarioSalida;
    conToken: false;
    estado: "200";
  };
  /** Leer un itinerario, solo con el token de su perfil */
  leer_itinerario: {
    metodo: "GET";
    ruta: "/api/v1/itinerarios/{itinerario_id}";
    parametros: { itinerario_id: string };
    cuerpo: undefined;
    respuesta: ItinerarioSalida;
    conToken: true;
    estado: "200";
  };
  /** Crear el perfil con la duración y P1 a P5 */
  crear_perfil: {
    metodo: "POST";
    ruta: "/api/v1/perfiles";
    parametros: Record<string, never>;
    cuerpo: RespuestasEntrada;
    respuesta: PerfilCreadoSalida;
    conToken: false;
    estado: "201";
  };
  /** Leer el perfil vigente, con P4, solo con su token */
  leer_perfil: {
    metodo: "GET";
    ruta: "/api/v1/perfiles/{perfil_id}";
    parametros: { perfil_id: string };
    cuerpo: undefined;
    respuesta: PerfilSalida;
    conToken: true;
    estado: "200";
  };
  /** Generar un itinerario desde la versión vigente del perfil */
  generar_itinerario: {
    metodo: "POST";
    ruta: "/api/v1/perfiles/{perfil_id}/itinerarios";
    parametros: { perfil_id: string };
    cuerpo: undefined;
    respuesta: ItinerarioSalida;
    conToken: true;
    estado: "201";
  };
  /** Editar las respuestas: revalida todo y, si algo cambió, crea una versión nueva */
  editar_respuestas: {
    metodo: "PUT";
    ruta: "/api/v1/perfiles/{perfil_id}/respuestas";
    parametros: { perfil_id: string };
    cuerpo: RespuestasEntrada;
    respuesta: PerfilEditadoSalida;
    conToken: true;
    estado: "200";
  };
  /** Estado del servicio */
  ver_salud: {
    metodo: "GET";
    ruta: "/health";
    parametros: Record<string, never>;
    cuerpo: undefined;
    respuesta: EstadoServicio;
    conToken: false;
    estado: "200";
  };
}

type ValorDeOperaciones = { [K in keyof Operaciones]: {
  metodo: Operaciones[K]["metodo"];
  ruta: Operaciones[K]["ruta"];
  estado: Operaciones[K]["estado"];
  conToken: Operaciones[K]["conToken"];
} };

export const OPERACIONES = {
  ver_cuestionario: { metodo: "GET", ruta: "/api/v1/cuestionario", estado: "200", conToken: false },
  leer_itinerario: { metodo: "GET", ruta: "/api/v1/itinerarios/{itinerario_id}", estado: "200", conToken: true },
  crear_perfil: { metodo: "POST", ruta: "/api/v1/perfiles", estado: "201", conToken: false },
  leer_perfil: { metodo: "GET", ruta: "/api/v1/perfiles/{perfil_id}", estado: "200", conToken: true },
  generar_itinerario: { metodo: "POST", ruta: "/api/v1/perfiles/{perfil_id}/itinerarios", estado: "201", conToken: true },
  editar_respuestas: { metodo: "PUT", ruta: "/api/v1/perfiles/{perfil_id}/respuestas", estado: "200", conToken: true },
  ver_salud: { metodo: "GET", ruta: "/health", estado: "200", conToken: false },
} satisfies ValorDeOperaciones;
