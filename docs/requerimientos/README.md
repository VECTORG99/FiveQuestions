# Requerimientos

Fuentes:

- [`Requerimientos_FiveQuestions_mvp.xlsx`](Requerimientos_FiveQuestions_mvp.xlsx): 21 requerimientos del MVP (7 RF, 5 RD, 6 RN y 3 RNF).
- [`Requerimientos_FiveQuestions_futuro.xlsx`](Requerimientos_FiveQuestions_futuro.xlsx): 75 requerimientos de la plataforma Turismo Valdivia, que incluyen los 21 del MVP.

Este índice copia de las planillas el ID y el nombre de cada requerimiento, tal como están escritos (sin tildes incluidas), más la prioridad en la tabla del MVP, y agrega los issues que lo cubren. Ante una diferencia, manda la planilla.

## MVP: 21 de 21 cubiertos

| ID | Requisito | Prioridad | Issues |
|---|---|---|---|
| RF-5Q-01 | Iniciar cuestionario | Alta | #18, #34 |
| RF-5Q-02 | Una alternativa por pregunta | Alta | #18, #34 |
| RF-5Q-03 | Guardar respuestas | Alta | #19, #20 |
| RF-5Q-04 | Editar respuestas | Media | #19, #31, #35 |
| RF-5Q-05 | Perfil de viaje | Alta | #19, #24 |
| RF-5Q-06 | Validacion de respuestas | Media | #19 |
| RF-5Q-07 | Redirigir a itinerario | Alta | #24, #27, #30, #35 |
| RD-5Q-01 | Cantidad de personas (P1) | Alta | #18, #24 |
| RD-5Q-02 | Presupuesto (P2) | Alta | #18, #24 |
| RD-5Q-03 | Actividades (P3) | Alta | #13, #15, #18, #24, #26 |
| RD-5Q-04 | Condiciones medicas (P4) | Alta | #18, #21, #24 |
| RD-5Q-05 | Motivo de viaje (P5) | Alta | #18, #24, #26 |
| RN-5Q-01 | Una opcion por pregunta | Alta | #18, #19 |
| RN-5Q-02 | Presupuesto maximo | Alta | #13, #14, #25, #28 |
| RN-5Q-03 | Ajuste por cantidad de personas | Alta | #13, #14, #25, #28 |
| RN-5Q-04 | Excluir actividades incompatibles | Alta | #13, #14, #21, #25, #28 |
| RN-5Q-05 | Filtro por alergias alimentarias | Alta | #13, #14, #21, #25, #28 |
| RN-5Q-06 | Priorizar por motivo | Media | #13, #26 |
| RNF-5Q-01 | Datos medicos confidenciales | Alta | #21 |
| RNF-5Q-02 | Cuestionario breve | Media | #20, #34 |
| RNF-5Q-03 | Alternativas claras | Media | #18, #34 |

## Requerimientos de la versión futura que el MVP ya usa

El informe de arquitectura asigna al MVP estos requerimientos de la planilla futura (por ejemplo, la API pública cita RD-06 y RD-07, y la sección 8 cita los ERR):

| ID | Requisito | Issues |
|---|---|---|
| ERR-01 | Mensajes claros | #33, #38 |
| ERR-02 | Logs | #7, #28, #38 |
| ERR-04 | Persistencia de datos | #19 |
| RD-06 | Itinerarios personalizados | #27, #30, #31, #35 |
| RD-07 | Recomendaciones | #27, #30, #35 |
| RNF-05 | Nuevos destinos | #13, #15 |
| RNF-06 | Tiempo de servicio | #40 |
| RNF-07 | Respaldos | #39 |
| RNF-08 | Recuperacion | #39 |
| RNF-11 | Proteccion de datos | #21 |
| RNF-12 | Cifrado en transito | #40 |
| RNF-13 | Facilidad de uso | #32, #34, #36 |
| RNF-14 | Multiplataforma | #8, #9, #32, #34, #35, #36 |
| RNF-15 | Codigo documentado | #7, #10, #22, #33, #41 |
| RNF-16 | Pruebas | #7, #10, #22, #33, #36 |

## Preguntas abiertas que afectan a los requerimientos

| Issue | Tema |
|---|---|
| #16 | Cómo se traducen las alternativas a valores del motor (días, presupuesto y personas). |
| #17 | Tratamiento de P4: alérgeno, varias condiciones, consentimiento y eliminación. |
| #43 | Qué entrega el motor cuando ningún plan cabe en el presupuesto. |
| #23 | Si el MVP integra APIs externas reales y qué LLM usa. |
