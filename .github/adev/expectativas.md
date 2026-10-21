# Contrato de expectativas del dueño

Registro según el contrato de expectativas humanas y el modelo de riesgo y autoridad de A-Dev Hardness. Resume el plan del proyecto y las decisiones del dueño; si algo aquí contradice el plan, manda el plan y se corrige este archivo.

| Campo | Contenido |
|---|---|
| **Intención** | Convertir la arquitectura de FiveQuestions en un plan ejecutable en GitHub e implementarlo un issue a la vez, con una revisión independiente en cada PR y un reporte en cada punto de control. |
| **Resultado esperado** | Un MVP funcional de punta a punta (web → API → PostgreSQL) que entrega un itinerario por día que respeta presupuesto, grupo y salud, conectado con APIs reales y probadas, con Q1 a Q4 verificados. |
| **Restricciones** | Las políticas `HD-FQ-*`; el stack Next.js + FastAPI + PostgreSQL; el alcance del MVP; español de Chile; repositorio privado; todos los derechos reservados. |
| **Autoridad** | Dueño: VECTORG99. Delegado al agente: el ciclo por issue (rama, commits, push de la rama, PR, comentarios y etiquetas del issue) y, mientras el repositorio tenga un solo integrante, la revisión y el merge de los PR. Todo lo demás según la tabla de autoridad por acción. |
| **No objetivos** | Cuentas, login y roles; favoritos, calificaciones, prestadores y administración; integraciones externas; colas y microservicios; cambiar un ADR sin aprobación; desplegar sin aprobación. |
| **Criterios de aceptación** | Los de cada milestone (F0 a F7) y los escenarios Q1 a Q4. |
| **Incertidumbre** | Issues `pregunta` abiertos: #6 (estado de los ADR), #12 (fuente del catálogo), #23 (APIs externas y LLM) y #37 (plataforma de despliegue). #16 (alternativas a valores), #17 (tratamiento de P4) y #43 (qué entregar cuando ningún plan cabe en el presupuesto) tienen una decisión provisional, la opción recomendada en la consulta del 21-oct-2026, que expiró sin respuesta; se implementa así hasta que el dueño la confirme o la cambie. |
| **Condiciones de detención** | Algo que no está en las fuentes y bloquea el issue en curso; dos fallas con el mismo error; una acción que requiere aprobación; un conflicto de políticas sin resolver; una validación que no demuestra el resultado prometido. |

## Decisiones del dueño (21-oct-2026)

- Repositorio privado `VECTORG99/FiveQuestions`, sin licencia de código abierto.
- A-Dev como doctrina de buenas prácticas y como harness del proyecto.
- El objetivo es un MVP conectado con APIs reales y probadas (HD-FQ-TEST-001). Si eso incluye integraciones externas o un LLM real queda abierto en #23.
- El tablero se pospone hasta autorizar el scope `project` de `gh` (#5).
- Los documentos fuente viven dentro del proyecto, en `docs/`.
- Mientras el repositorio tenga un solo integrante, el agente revisa y mergea los PR. Condiciones: checks requeridos en verde, una revisión independiente hecha con un segundo modelo y publicada en el PR, cada hallazgo corregido o respondido, squash y sin auto-merge (HD-FQ-GOV-001).
- Avanzar por todas las fases sin esperar aprobación en los puntos de control; el reporte de fase se publica igual (HD-FQ-FASE-001).

## Autoridad por acción

Clases: **R0** solo lectura; **R1** escritura local reversible; **R2** destructiva o difícil de revertir; **R3** efecto externo.

| Acción | Clase | ¿Autónoma? | Condición |
|---|---|---|---|
| Leer archivos, issues, PRs y checks | R0 | Sí | Dentro del proyecto. |
| Crear o editar archivos del issue en curso y correr pruebas | R1 | Sí | Solo el alcance del issue; se revierte con git. |
| Crear la rama del issue | R1 | Sí | Desde `main` al día. |
| Commitear los archivos del issue | R1 | Sí | Solo rutas nombradas, sin cambios ajenos. |
| Hacer push de la rama del issue y abrir su PR | R3 | Sí, lo autoriza el ciclo por issue | Con `Closes #N`; nunca a `main`. |
| Comentar o etiquetar el issue en curso, incluidas `bloqueado` y `pregunta` | R3 | Sí | Sin datos sensibles. |
| Abrir un issue `pregunta` | R3 | Sí | HD-FQ-SRC-001. |
| Borrar ramas propias ya mergeadas | R2 | Sí | Tras verificar el merge. |
| Mergear a `main` | R3 | Sí, delegado por el dueño | Checks requeridos en verde y revisión independiente publicada en el PR, con sus hallazgos resueltos; squash; sin auto-merge. |
| Borrar ramas o archivos que el agente no creó | R2 | No | Aprobación explícita. |
| Cambiar protecciones u opciones del repositorio | R3 | No | Aprobación explícita. |
| Agregar dependencias pesadas o servicios de pago | R3 | No | Aprobación explícita. |
| Cambiar un ADR | R2 | No | Aprobación explícita. |
| Reescribir la historia o hacer force-push | R2 | No | Aprobación explícita. |
| Rotar o revocar credenciales | R2 | No | Aprobación explícita. |
| Desplegar, publicar o enviar mensajes fuera del repositorio | R3 | No | Aprobación explícita (F7). |

Una aprobación vale para el objetivo nombrado (un PR, una rama, un ADR) y no se transfiere a otro. Un paso de menor riesgo no autoriza el siguiente de mayor riesgo.

## Al entregar

Cada entrega informa qué campos de este contrato la gobernaron, qué se hizo, la evidencia de validación, la incertidumbre que queda y cualquier aprobación pedida o recibida, con el formato de reporte por issue de [`fq-ciclo-issue`](skills/fq-ciclo-issue/SKILL.md#reporte-por-issue) y el de fase de [`fq-inspeccion`](skills/fq-inspeccion/SKILL.md#reporte-de-fase).
