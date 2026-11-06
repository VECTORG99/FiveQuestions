# apps/web

Web de FiveQuestions en Next.js (App Router) con TypeScript (ADR-04): una sola aplicación adaptable a móvil y escritorio, sin app nativa (RNF-14).

Consume la API real a través de un cliente tipado que se genera desde el contrato OpenAPI publicado en `docs/api`. El código del producto no lleva datos simulados (HD-FQ-TEST-001).

## Desarrollo local

Requisitos: Node.js 23.6 o superior. Desde `apps/web`:

```bash
npm ci                                            # dependencias fijadas en package-lock.json
export NEXT_PUBLIC_API_URL=http://127.0.0.1:8000  # la API real (ver apps/api/README.md)
npm run dev                                       # http://localhost:3000
```

`NEXT_PUBLIC_API_URL` se incorpora al compilar: para un build distinto hay que recompilar.

## Calidad

```bash
npm run lint        # ESLint con las reglas de Next.js (core web vitals y TypeScript), sin advertencias
npm run typecheck   # tsc --noEmit en modo estricto
npm test            # Vitest
npm run build       # build de producción (salida standalone para el contenedor)
```

ESLint queda en la serie 9 porque los plugins de `eslint-config-next` (react, import y jsx-a11y) todavía no declaran soporte para ESLint 10.

## Design System

Los tokens están en `src/estilos/tokens.css`: paleta río, coral y naranja, tipografía, radios, espaciado y foco. Es el único archivo con colores literales, y los componentes usan sus variables. La prueba `sin-colores-sueltos.test.ts` lo verifica; la única excepción es `themeColor` en `layout.tsx`, que debe ser el río.

Poppins Regular y Bold se sirven desde la propia web. Son el subconjunto latino en `src/estilos/fuentes/`, con su licencia OFL, y Next.js las publica con hash en `/_next/static/media`. No se piden a un tercero en cada visita.

`tokens.test.ts` comprueba que la paleta sea la de la ficha del prototipo y calcula el contraste WCAG 2.1 de cada par que usan las pantallas. El texto debe llegar a 4,5:1, y bordes, íconos y foco, a 3:1. El texto sobre coral va siempre oscuro, porque el blanco no llega a 4,5:1. El gris de controles no se usa para texto.

El foco visible es un contorno de 3 px, separado 2 px del control, en todo elemento que se alcanza con teclado. Es oscuro sobre fondos claros y blanco dentro de las zonas río u oscuras, que llevan la clase `sobre-oscuro`.

## Mapa

`src/componentes/MapaItinerario.tsx` muestra los lugares de cada día con MapLibre GL y teselas raster de OpenStreetMap (#77), sin claves ni proveedores privativos. Se abre con «Ver mapa», bajo las tarjetas del día.

- Las coordenadas vienen del catálogo a través de la API. Un ítem sin coordenadas, como los de un itinerario guardado antes de #77, no tiene marcador, y una nota dice cuántos faltan: el mapa no inventa ubicaciones.
- Los ítems con las mismas coordenadas comparten marcador y popup, para que no se tapen.
- Es la única parte de la web que pide recursos a un tercero: al abrir el mapa, el navegador descarga las teselas del proveedor. Si no llega ninguna, se muestra un aviso con «Reintentar» en vez de un mapa gris.
- `NEXT_PUBLIC_MAPA_TESELAS_URL` cambia el proveedor (plantilla con `{z}/{x}/{y}`). Vacía, usa `https://tile.openstreetmap.org/{z}/{x}/{y}.png`. Se incorpora al compilar. Las teselas de la OpenStreetMap Foundation siguen una [política de uso](https://operations.osmfoundation.org/policies/tiles/) que no garantiza disponibilidad y limita el uso intensivo, así que en producción conviene un proveedor propio o contratado; con otro proveedor hay que revisar también la atribución.
- MapLibre carga su worker como recurso estático del build (`setWorkerUrl`), porque el bundle de Next no lo deja junto al módulo.
- Los textos de los controles de MapLibre se pasan en español con la opción `locale`.

## Errores

Los errores se explican en español y nunca muestran el detalle técnico (ERR-01, #38):

- `AvisoDeError` muestra el mensaje y, si falló el servidor, «Si el problema sigue, comparte este código con soporte», con el identificador de la solicitud. Con ese código se encuentra la solicitud en los logs de la API (ERR-02). Un error 4xx no lo muestra, porque el turista lo resuelve con el mensaje. Si la respuesta viene de un proxy intermedio (un 502 o 504 sin cuerpo de la API), solo hay código cuando ese proxy deja una cabecera `X-Request-ID` segura.
- `src/app/not-found.tsx` reemplaza la página 404 de Next; `src/app/error.tsx`, la de error de una pantalla, con «Reintentar»; y `src/app/global-error.tsx`, la de un fallo del layout raíz, con su propio documento en `es-CL`. La página de error lleva el foco a su título al aparecer, para que un lector de pantalla anuncie el fallo. Si Next entrega el `digest` de un error del servidor, se muestra como código para soporte.

## e2e

Los e2e corren contra el stack real, sin mocks (#36): la web de Next en local y la API con PostgreSQL con la semilla de ejemplo.

```bash
npm run e2e
```

Por defecto, `e2e/entorno.mts` levanta `api` y `db` con `docker compose` (o `podman compose`) usando `infra/compose.e2e.yml`, que deja la base accesible desde el huésped, y carga la semilla con `fq-catalogo cargar ... --ejemplo`. Con `E2E_MODO=local`, en vez de Compose, reutiliza una base PostgreSQL local que ya corra y arranca la API con `uv run uvicorn`: sirve en máquinas sin Docker. La URL de la base y la clave de P4 vienen del entorno, los mismos que usan las pruebas de la API.

Playwright corre cada escenario en escritorio (1440 × 900) y en móvil (390 × 844), los tamaños del prototipo. Los escenarios: flujo feliz, editar respuestas → itinerario desactualizado → regenerado, cuestionario solo con teclado, el caso de un itinerario sin el token de su pestaña, 0 errores de axe en inicio, preguntas, resumen e itinerario, y el mapa del itinerario (#77): sus marcadores, el detalle con teclado, axe con el mapa abierto y el aviso sin teselas. Las teselas son de un tercero, así que esos escenarios las sirven o las cortan con `page.route`. Los errores (#38): una dirección que no existe y un itinerario que no existe, en español y con axe.

## Cliente de la API

`tsconfig.json` activa `allowImportingTsExtensions` porque `scripts/generar-api.mts` importa `src/api/esquema.ts`
con su extensión. Exige `noEmit`: si algún día se activa la emisión, `tsc` deja de compilar. `npm run typecheck` y
`npm run api:generar` ejecutan TypeScript directo, así que hace falta Node 23.6 o superior.

`src/api/esquema.ts` se genera desde `docs/api/openapi.json` con `npm run api:generar`, que usa `scripts/generar-api.mts`, sin dependencias. Tiene los tipos de cada esquema y, por operación, el método, la ruta, los parámetros, el cuerpo, la respuesta y si pide token. No se edita a mano.

- `npm run typecheck` primero verifica que el archivo generado coincida con el contrato. Si el contrato cambió y no se regeneró, falla con «corre npm run api:generar». Después corre `tsc`, que falla si el código usa algo que el contrato ya no tiene.
- `esquema.test.ts` hace la misma verificación en `npm test`, así que la CI la corre en el job Web.
- `src/api/cliente.ts` expone una función por operación: `cuestionario`, `crearPerfil`, `leerPerfil`, `editarRespuestas`, `generarItinerario` y `leerItinerario`. Los errores llegan como `ErrorDeApi`, con el mensaje en español de la API (ERR-01). Si la respuesta no trae ese mensaje, por ejemplo con un 502 del proxy o sin conexión, usa uno propio según el estado. Nunca muestra el detalle técnico. `ErrorDeApi.idSolicitud` guarda el `X-Request-ID` de la solicitud (del cuerpo del error o de la cabecera, solo si calza con el patrón seguro), y `problemaDe` lo ofrece como código para soporte cuando falló el servidor (5xx).

## Plan

| Issue                                                                                                                    | Qué agrega                                                               |
| ------------------------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------ |
| [#8](https://github.com/VECTORG99/FiveQuestions/issues/8)                                                                | Proyecto Next.js con TypeScript, ESLint, Vitest y una página vacía (F1). |
| [#32](https://github.com/VECTORG99/FiveQuestions/issues/32)                                                              | Tokens del Design System: paleta río, coral y naranja, y Poppins (F6).   |
| [#33](https://github.com/VECTORG99/FiveQuestions/issues/33)                                                              | Cliente de API tipado desde el OpenAPI (F6).                             |
| [#34](https://github.com/VECTORG99/FiveQuestions/issues/34), [#35](https://github.com/VECTORG99/FiveQuestions/issues/35) | Pantallas del prototipo (F6).                                            |
| [#36](https://github.com/VECTORG99/FiveQuestions/issues/36)                                                              | e2e con Playwright contra el stack real y auditoría con axe (F6).        |
| [#77](https://github.com/VECTORG99/FiveQuestions/issues/77)                                                              | Mapa del itinerario con MapLibre y teselas de OpenStreetMap (F6).        |

Las pantallas de referencia están en `docs/diseno/FiveQuestions_Prototipo_pantallas.pdf`.
