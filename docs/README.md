# Documentación de FiveQuestions

| Carpeta | Contenido | Tipo |
|---|---|---|
| [`arquitectura/`](arquitectura) | `FiveQuestions_Arquitectura_arc42_4mas1.pdf`: informe arc42 con el modelo de vistas 4+1, ADR-01 a ADR-08 y escenarios de calidad Q1 a Q12 (18 páginas, 14-oct-2026). `FiveQuestions_diagramas.drawio`: los 7 diagramas editables, una página por figura (contexto, escenarios, vista lógica, procesos, desarrollo, vista física y motor de recomendación). | Fuente |
| [`diseno/`](diseno) | `FiveQuestions_Prototipo_pantallas.pdf`: prototipo móvil y de escritorio (25 páginas, 15-oct-2026), y su [ficha](diseno/README.md) con el flujo, los tokens visuales, el contraste y las brechas. | Fuente y ficha derivada |
| [`requerimientos/`](requerimientos) | Planillas del MVP (21 requerimientos) y de la versión futura (75), y el [índice](requerimientos/README.md) que traza cada requerimiento del MVP a sus issues. | Fuente e índice derivado |
| [`adr/`](adr) | ADR-01 a ADR-08 extraídos del informe (secciones 4 y 9), en estado Propuesta. | Derivado |
| [`api/`](api) | `openapi.json`: contrato OpenAPI generado desde la API, que consume la web. Su [README](api/README.md) explica cómo regenerarlo. | Generado |

## Regla de fuentes

Estos documentos son la base del plan. Lo que no está aquí no se inventa: se abre un issue con la etiqueta `pregunta` y se sigue con lo que no dependa de esa respuesta.

Las fichas, los índices y los ADR resumen las fuentes y citan la sección o página de origen. Ante cualquier diferencia, manda el documento fuente.
