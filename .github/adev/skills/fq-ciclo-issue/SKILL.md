---
name: fq-ciclo-issue
description: Entregar un issue del plan de FiveQuestions de punta a punta (rama, pruebas primero, implementación mínima, verificación local y PR). Úsala para trabajar un issue con milestone F0 a F7; no para mergear, cambiar ADR o protecciones, desplegar ni hacer trabajo sin issue.
---

# Ciclo por issue

## Identidad

- **Propósito**: convertir un issue con criterios verificables en un PR revisable que lo cierra.
- **Dueño**: el dueño del repositorio.
- **Revisión**: cuando cambie la forma de trabajo del plan o una política citada aquí.

## Activación

- **Se activa con**: «trabaja el issue #N», «sigue con la siguiente tarea de F<n>», o un issue del plan asignado.
- **No se activa con**: cambiar un ADR, cambiar protecciones, desplegar, investigar sin implementar (usar `fq-inspeccion`) o trabajo que no tiene issue.
- **Precondiciones**: el issue existe y tiene criterios verificables; sus dependencias («Depende de») están mergeadas; el árbol de trabajo está limpio; el reporte de la fase anterior con punto de control está publicado.

## Contrato

- **Entradas**: el número del issue.
- **Salidas**: la rama `tipo/N-descripcion`, commits en Conventional Commits y en español, un PR con `Closes #N` y el reporte por issue.
- **Herramientas**: git, gh y las herramientas locales del proyecto.
- **Efectos**: R1 en el workspace. R3 autorizados por el ciclo: push de la rama del issue, abrir su PR, comentar o etiquetar el issue, publicar la revisión y mergear con squash cuando se cumplen las condiciones de HD-FQ-GOV-001. Ningún otro efecto remoto.
- **Invariantes**: `main` nunca recibe pushes; solo se tocan rutas del issue; nada de secretos ni de P4 fuera de su lugar; la terminal nunca pide credenciales: los comandos de red, las pruebas y los gates corren con stdin cerrado (`</dev/null`), `GIT_TERMINAL_PROMPT=0` y `GIT_ASKPASS=/bin/true`.
- **Políticas**: HD-FQ-FLOW-001, HD-FQ-TEST-001, HD-FQ-SEC-001, HD-FQ-PRIV-001, HD-FQ-ATTR-001, HD-FQ-GOV-001, HD-FQ-SRC-001, HD-FQ-FASE-001 y HD-FQ-LANG-001; además HD-FQ-MOTOR-001 y HD-FQ-ARCH-001 según el área.

## Secuencia obligatoria

1. Leer el issue con sus comentarios (`gh issue view N --comments`) y verificar que sus dependencias estén mergeadas.
2. Higiene de ramas (regla 50 de `ADEV.md`): `git fetch`, `main` igual a `origin/main` y una rama fresca `tipo/N-descripcion`.
3. Mover el issue a «En curso» cuando exista el tablero (#5).
4. Escribir primero las pruebas de los criterios de aceptación y verlas fallar.
5. Implementar lo mínimo para que pasen.
6. Correr lint, tipos y pruebas en local, con stdin cerrado.
7. Hacer commits atómicos en Conventional Commits, en español y sin atribución.
8. Hacer push de la rama y abrir el PR con la plantilla: `Closes #N`, qué cambia, cómo probarlo y requerimientos.
9. Verificar los checks con `gh pr checks` y mover el issue a «En revisión».
10. Pedir la revisión independiente a un segundo modelo con el diff, el issue y las políticas; verificar cada hallazgo, corregir los válidos con commits nuevos y responder los que no aplican.
11. Publicar la revisión en el PR (`gh pr review N --comment`) con los hallazgos y cómo se resolvió cada uno, sin nombrar al modelo como autor (HD-FQ-ATTR-001).
12. Con los checks en verde y la rama al día, mergear con squash y borrar la rama (`gh pr merge N --squash --delete-branch`); mover el issue a «Hecho».
13. Reportar con el formato por issue. Si el issue cierra una fase con punto de control, publicar además el reporte de fase (HD-FQ-FASE-001) y seguir.

## Juicio, aprobaciones y detención

- **Puede decidir solo**: nombres internos, estructura de las pruebas y refactors locales necesarios para el issue.
- **Requiere aprobación**: todo lo que enumera HD-FQ-GOV-001.
- **Se detiene cuando**: falta una dependencia; un criterio no se puede verificar; algo no está en las fuentes (abre un issue `pregunta` y sigue con lo que no dependa de él); el mismo error falla dos veces (etiqueta `bloqueado` y comenta lo que probó); o una acción supera los efectos autorizados.
- **Escala con**: lo que intentó, la política o decisión que falta y la acción segura más pequeña que sigue.

## Verificación y evidencia

- **Criterios**: los del issue, demostrados con pruebas que corren en la CI.
- **Evidencia**: rama, SHA, resultado de las pruebas (x de y), checks del PR y requerimientos cubiertos.
- **Limpieza**: ningún archivo temporal en los commits; las ramas propias se borran después del merge.

## Reporte por issue

```json
{
  "issue": "#N",
  "estado": "hecho | en revisión | bloqueado",
  "pr": "#N",
  "pruebas": "x pasan / y total",
  "requerimientos_cubiertos": [],
  "notas": ""
}
```

## Modos de falla

| Falla | Detección | Respuesta | Evidencia |
|---|---|---|---|
| Dependencia abierta | Lectura del issue | No empezar y avisar | Issue y dependencia |
| Falta información | Regla de fuentes | Issue `pregunta` | Enlace al issue |
| Check en rojo | `gh pr checks` | Corregir; tras dos fallas iguales, `bloqueado` | Log del check |
| Acción que requiere aprobación | Tabla de autoridad | Pedirla y esperar | Pedido registrado |

Los casos de evaluación están en [`evaluaciones.md`](evaluaciones.md).
