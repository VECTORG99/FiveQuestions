# Harness A-Dev de FiveQuestions

Este directorio aplica el marco Hardness de [A-Dev](https://github.com/scanalesespinoza/adev) al proyecto. Convierte las expectativas del dueño en políticas con autoridad y precedencia, en skills acotadas y en un check que deja evidencia en cada PR:

`expectativa del dueño → política aplicable → skill acotada → acción autorizada → evidencia → evaluación`

## Por dónde empezar

1. [`AGENTS.md`](../../AGENTS.md), en la raíz: el contexto, las reglas y el ciclo por issue.
2. Este archivo: qué contiene el harness, qué manda y cómo se valida.
2. [`ADEV.md`](../../ADEV.md): la doctrina A-Dev. Es un espejo fiel del upstream, en inglés, y no se edita aquí.
3. [`expectativas.md`](expectativas.md): qué autorizó el dueño, qué no, y cuándo detenerse.
4. Las políticas `HD-FQ-*` que apliquen a la tarea.
5. La skill que corresponda: [`fq-ciclo-issue`](skills/fq-ciclo-issue/SKILL.md) para entregar un issue, o [`fq-inspeccion`](skills/fq-inspeccion/SKILL.md) para orientarse o reportar sin efectos.

La entrada del repositorio es [`AGENTS.md`](../../AGENTS.md), en la raíz ([#46](https://github.com/VECTORG99/FiveQuestions/issues/46)); este archivo es el detalle del harness.

## Precedencia

Cuando dos instrucciones chocan, manda la de mayor autoridad (modelo de precedencia de A-Dev Hardness): 1, seguridad, ley y privacidad; 2, decisiones explícitas del dueño, es decir, el plan del proyecto; 3, doctrina del repositorio (`ADEV.md`) y arquitectura; 4, overlays por tarea o carpeta; 5, la skill elegida; 6, prácticas generales y ejemplos. Por eso, en este repositorio:

- se escribe en español de Chile, aunque la regla 8 de `ADEV.md` pida inglés (HD-FQ-LANG-001);
- no se habilita auto-merge, aunque la regla 29 lo sugiera: el agente mergea por delegación del dueño, con los checks en verde y una revisión independiente publicada en el PR (HD-FQ-GOV-001);
- ningún agente figura como autor, aunque la regla 10 de colaboración multiagente lo sugiera (HD-FQ-ATTR-001);
- el handoff es el issue y su PR: no hay workspace compartido, así que las reglas 26 y 27 no aplican.

Si después de aplicar este orden queda un conflicto material, el agente se detiene y pregunta.

## Contenido

| Ruta | Qué es |
|---|---|
| [`expectativas.md`](expectativas.md) | Contrato de expectativas del dueño y autoridad por acción (R0 a R3). |
| [`policies/`](policies) | Políticas `HD-FQ-*` del proyecto, validadas contra el schema del upstream. |
| [`policy-schema.json`](policy-schema.json) | Schema de políticas de A-Dev (espejo). |
| [`fixtures/`](fixtures) | Fixtures del upstream, uno válido y uno inválido: prueban que el validador detecta violaciones. |
| [`skills/fq-ciclo-issue/`](skills/fq-ciclo-issue/SKILL.md) | Entregar un issue de punta a punta. |
| [`skills/fq-inspeccion/`](skills/fq-inspeccion/SKILL.md) | Orientarse, auditar y reportar sin efectos. |
| [`scripts/validar_harness.py`](scripts/validar_harness.py) | Valida políticas, fixtures, espejos del upstream y skills. |
| [`scripts/revisar_pr.py`](scripts/revisar_pr.py) | Revisa la forma de cada PR contra las políticas. |
| [`upstream.json`](upstream.json) | Commit fijado del upstream y sha256 de cada espejo. |
| [`LICENSE-ADEV`](LICENSE-ADEV) | Licencia Apache-2.0 del material que viene de A-Dev. |

## Políticas

| ID | Autoridad | Qué exige | Cómo se verifica |
|---|---|---|---|
| HD-FQ-PRIV-001 | Seguridad (1) | P4 cifrada por campo, clave fuera de la base, nunca en un LLM, logs ni errores; solo se serializa en la respuesta a su dueño; lecturas auditadas. | Prueba Q4 y pruebas de logs y payload (F3, F4). |
| HD-FQ-SEC-001 | Seguridad (1) | Ningún secreto en el repo; `.env.example` solo con nombres. | Check del PR. |
| HD-FQ-TEST-001 | Dueño (2) | APIs reales y probadas: integración contra PostgreSQL real, contrato OpenAPI sin deriva y e2e contra el stack. | CI desde F1. |
| HD-FQ-GOV-001 | Dueño (2) | Aprobación del dueño para borrados ajenos, protecciones, dependencias pesadas, ADR y despliegue; merge delegado con revisión independiente. Sin auto-merge. | Aviso del check y revisión publicada en el PR antes del merge. |
| HD-FQ-ATTR-001 | Dueño (2) | Ninguna atribución a agentes. | Check del PR. |
| HD-FQ-LANG-001 | Dueño (2) | Español de Chile en docs, issues, PRs y commits. | Revisión humana. |
| HD-FQ-SRC-001 | Dueño (2) | No inventar: lo que falta en las fuentes va a un issue `pregunta`. | Revisión humana. |
| HD-FQ-FASE-001 | Dueño (2) | Publicar el reporte en cada punto de control y marcar los bloqueos. | Reporte de fase. |
| HD-FQ-MOTOR-001 | Repositorio (3) | Restricciones duras deterministas; validador y plan heurístico de respaldo. | Pruebas por propiedades (F4). |
| HD-FQ-ARCH-001 | Repositorio (3) | Un módulo solo usa a otro por su capa de aplicación. | Prueba de arquitectura (F1). |
| HD-FQ-FLOW-001 | Repositorio (3) | Rama por issue, PR con `Closes #N`, Conventional Commits y CI en verde. | Check del PR. |

El número entre paréntesis es el rango de autoridad del modelo de precedencia: un número menor manda.

## El check «Harness A-Dev»

Lo define [`.github/workflows/harness.yml`](../workflows/harness.yml), corre en cada PR hacia `main` y en cada push a `main`, y es un check requerido por la protección de `main`:

1. Corre las pruebas del harness.
2. Corre `validar_harness.py`.
3. En un PR, corre `revisar_pr.py`: una violación MUST hace fallar el check; los cambios que requieren aprobación y las recomendaciones SHOULD solo se informan en el resumen del job.

El check no aprueba ni mergea: el merge sigue HD-FQ-GOV-001.

## Correrlo en local

```bash
export GIT_TERMINAL_PROMPT=0 GIT_ASKPASS=/bin/true
python -m pip install -r .github/adev/scripts/requirements.txt </dev/null
python -m pytest -q .github/adev/scripts/tests </dev/null
python .github/adev/scripts/validar_harness.py </dev/null
```

Los comandos de red, las pruebas y los gates corren sin TTY interactivo: stdin cerrado (`</dev/null`), `GIT_TERMINAL_PROMPT=0` y `GIT_ASKPASS=/bin/true`. Ninguno debe pedir una contraseña en la terminal del dueño.

## Upstream y licencia

- Upstream fijado: `scanalesespinoza/adev` en el commit `82bf9d8533121b2f7e95af8dead1780fd9155673` (23-ago-2026); el detalle está en [`upstream.json`](upstream.json).
- Espejos sin ediciones locales: `ADEV.md`, `policy-schema.json`, `fixtures/` y `LICENSE-ADEV`. `validar_harness.py` compara su sha256.
- Derivados, traducidos y adaptados: [`skills/fq-inspeccion/SKILL.md`](skills/fq-inspeccion/SKILL.md) (de `adev-read-only-inspection`) y la estructura de `expectativas.md` y de `skills/fq-ciclo-issue/SKILL.md` (de las plantillas de Hardness).
- Esos archivos se distribuyen bajo Apache-2.0 ([`LICENSE-ADEV`](LICENSE-ADEV)). El resto del repositorio: todos los derechos reservados.

## Cómo cambiar el harness

- Una política nueva o un cambio de política entra en su propio PR, enlazado a un issue y aprobado por el dueño (HD-FQ-GOV-001).
- Una política nueva se justifica solo si el riesgo es real, se conoce su alcance mínimo, habría cambiado el resultado, se puede verificar y tiene dueño. Antes de crearla, busca una política existente que se pueda ampliar.
- Para actualizar el upstream: copiar los archivos del nuevo commit, actualizar `upstream.json` (commit y sha256) y revisar el diff de `ADEV.md` en el PR.
