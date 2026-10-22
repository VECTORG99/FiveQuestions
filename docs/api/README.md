# Contrato de la API

`openapi.json` es el contrato OpenAPI 3.1 de la API de FiveQuestions, generado desde FastAPI. La web lo consume para su cliente tipado (#33).

- **Fuente de verdad:** el código de `apps/api`. Este archivo es la copia publicada, y la prueba `tests/test_contrato_openapi.py` falla si la API cambia sin regenerarlo, así que la CI lo detecta en el PR.
- **Para regenerarlo**, desde `apps/api`:

  ```bash
  uv run python -m fivequestions.openapi --salida ../../docs/api/openapi.json
  ```

- **Errores:** todas las respuestas de error usan `RespuestaError`:

  ```json
  {"error": {"codigo": "…", "mensaje": "…", "detalles": [{"campo": "…", "mensaje": "…"}]}}
  ```

  Los mensajes van en español y nunca repiten lo enviado.

- **Token:** el perfil es anónimo (ADR-08). `POST /api/v1/perfiles` entrega un token una sola vez, y las demás operaciones del perfil lo piden como `Authorization: Bearer <token>`.
