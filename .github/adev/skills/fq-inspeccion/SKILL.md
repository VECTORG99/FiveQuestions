---
name: fq-inspeccion
description: Orientarse en FiveQuestions y reportar sin efectos, leyendo la doctrina, el harness, los issues, los PR y los checks para responder qué está hecho, qué falta y qué políticas aplican. Úsala al iniciar una sesión, para auditar o para armar el reporte de fase; no para editar, commitear, abrir PR ni cambiar nada remoto.
---

# Inspección de solo lectura

## Propósito

Inspeccionar el estado del proyecto y reportar lo pedido, las restricciones que aplican, la incertidumbre y el límite de la evidencia, sin causar efectos.

## Activación

- **Se activa con**: pedidos de inspeccionar, auditar, resumir, comparar o localizar; el inicio de una sesión; el reporte de fase.
- **No se activa con**: ediciones, commits, ramas, PR, merges, mensajes, despliegues o cualquier tarea que cambie el estado local o remoto. Para eso se usa una skill cuyo contrato permita el efecto, como `fq-ciclo-issue`.

## Entradas y salidas

- **Entradas**: el objetivo del pedido y, si los hay, rutas, issues o criterios de aceptación.
- **Salidas**: un reporte breve con las fuentes inspeccionadas, los hallazgos, las políticas que aplican, la validación hecha, la incertidumbre y la siguiente acción segura.
- **Fuera de alcance**: implementar, autorizar efectos y afirmar algo que las fuentes inspeccionadas no sostienen.

## Autoridad y efectos

- **Políticas**: se resuelven con la precedencia descrita en [`README.md`](../../README.md#precedencia) y con [`expectativas.md`](../../expectativas.md).
- **Permisos**: leer los archivos del repositorio y consultar issues, PR, checks y ramas con `gh` y `git` en modo lectura.
- **Efectos**: ninguno. No escribe archivos, no cambia el estado de git, no muta nada remoto, no envía mensajes ni expone datos sensibles.
- **Clase de riesgo**: R0, solo lectura.

## Invariantes

1. El estado local y remoto queda intacto.
2. Los hallazgos se separan de las inferencias, las propuestas y las brechas.
3. `ADEV.md` es la doctrina; las políticas `HD-FQ-*` son la capa del proyecto.
4. Un fixture, un ejemplo o una evaluación sintética no prueban un resultado operativo.
5. Un issue cerrado no prueba que el trabajo esté en `main`: se verifica el artefacto (`git cat-file -e origin/main:<ruta>`).

## Secuencia obligatoria

1. Registrar la intención, el resultado esperado, las restricciones, lo que queda fuera y la incertidumbre del pedido.
2. Confirmar que lo pedido es R0. Si no lo es, detenerse antes del efecto.
3. Leer el [README del harness](../../README.md) y las fuentes canónicas más acotadas para el tema.
4. Identificar las políticas que aplican por autoridad, alcance y prioridad; si queda un conflicto material, detenerse y escalar.
5. Inspeccionar solo lo necesario. Para un reporte de fase: `gh issue list --milestone "<milestone>" --state all`, `gh pr list --state all`, `gh pr checks <PR>` y `git log origin/main`.
6. Validar el reporte contra los criterios del pedido y anotar la incertidumbre que queda.

## Incertidumbre, detención y escalamiento

- **Incertidumbre**: una fuente faltante, un alcance ambiguo o una conclusión sin respaldo se marcan como brecha, no se rellenan con supuestos.
- **Detención**: cuando el pedido necesita un efecto mayor que R0, se niega el acceso a una fuente, se expondrían datos sensibles o la validación no sostiene la conclusión.
- **Escalamiento**: informar la acción bloqueada, el límite de política o de contrato, la decisión o autorización que falta y la acción segura más pequeña que sigue.

## Evidencia y validación

- **Registro**: rutas o enlaces de las fuentes, IDs de las políticas, comandos de lectura ejecutados y un resultado breve, sin datos sensibles.
- **Criterios**: cada hallazgo se traza a una fuente inspeccionada; no hubo efectos; la incertidumbre es explícita.

## Reporte de fase

Al cerrar una fase con punto de control (HD-FQ-FASE-001):

```json
{
  "fase": "F<n>",
  "issues_cerrados": [],
  "criterios_cumplidos": [],
  "riesgos_nuevos": [],
  "preguntas_abiertas": [],
  "siguiente_paso_propuesto": ""
}
```

Los casos de evaluación están en [`evaluaciones.md`](evaluaciones.md).

---

Derivado de `framework/hardness/skills/adev-read-only-inspection/SKILL.md` de [A-Dev](https://github.com/scanalesespinoza/adev) (commit `82bf9d8`), traducido y adaptado a FiveQuestions. Licencia Apache-2.0: ver [`LICENSE-ADEV`](../../LICENSE-ADEV).
