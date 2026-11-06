# Contrato de la API

`openapi.json` es el contrato OpenAPI 3.1 de la API de FiveQuestions, generado desde FastAPI. La web lo consume para su cliente tipado (#33).

- **Fuente de verdad:** el código de `apps/api`. Este archivo es la copia publicada, y la prueba `tests/test_contrato_openapi.py` falla si la API cambia sin regenerarlo, así que la CI lo detecta en el PR.
- **Para regenerarlo**, desde `apps/api`:

  ```bash
  uv run python -m fivequestions.openapi --salida ../../docs/api/openapi.json
  ```

- **Errores:** todas las respuestas de error usan `RespuestaError`:

  ```json
  {"error": {"codigo": "…", "mensaje": "…", "detalles": [{"campo": "…", "mensaje": "…"}], "id_solicitud": "…"}}
  ```

  Los mensajes van en español y nunca repiten lo enviado. `/health` reporta estado con `EstadoServicio`, no error.
  `id_solicitud` es el mismo valor de la cabecera `X-Request-ID`: la web lo muestra como código para soporte y
  permite encontrar la solicitud en los logs (ERR-02). Una ruta que no existe responde `404` con
  `ruta_no_encontrada`, un método que la ruta no admite responde `405` con `metodo_no_permitido`, y un error no
  controlado responde `500` con `error_interno`, sin trazas.

  Un mismo código puede tener descripciones distintas según la operación: el `422` de `GET /api/v1/perfiles/{id}`
  habla del identificador, y el de `POST` y `PUT .../respuestas`, de las respuestas del turista.

- **Campos obligatorios:** el esquema de `RespuestasEntrada` no declara `required`, porque la obligatoriedad se
  valida en la API y así responde con el formato de error de arriba. El cliente debe enviar la duración y P1 a P5.

- **Token:** el perfil es anónimo (ADR-08). `POST /api/v1/perfiles` entrega un token una sola vez, y las demás operaciones del perfil lo piden como `Authorization: Bearer <token>`.

- **Itinerarios:** `POST /api/v1/perfiles/{id}/itinerarios` responde `201` con el itinerario completo y su ruta en
  `Location`, y `GET /api/v1/itinerarios/{id}` lo vuelve a entregar. Los dos piden el token del perfil y responden
  con `Cache-Control: no-store`, porque `pedir_sin` se deriva de P4.

- **Edición de respuestas:** `PUT /api/v1/perfiles/{id}/respuestas` dice en `cambios` qué preguntas cambiaron. Si cambió alguna, se crea una
  versión nueva y los itinerarios anteriores quedan `desactualizado`, sin borrarse; si no cambió ninguna, no hay
  versión nueva. El estado se calcula también al leer el itinerario.
