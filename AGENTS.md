# ViajaTú · punto de entrada para agentes

ViajaTú arma itinerarios por Valdivia a partir de cinco preguntas: duración, personas, presupuesto,
actividades y cuidados de salud. El MVP es web → API → PostgreSQL, con APIs reales y probadas, sin mocks en el
producto.

## Orden de lectura

1. Este archivo: el contexto, las reglas y el ciclo por issue.
2. [`ADEV.md`](ADEV.md): la doctrina A-Dev, espejo fiel del upstream y no se edita aquí.
3. [`.github/adev/README.md`](.github/adev/README.md): qué contiene el harness, qué manda y cómo se valida.
4. [`.github/adev/expectativas.md`](.github/adev/expectativas.md): qué autorizó el dueño y cuándo detenerse.
5. Las políticas `HD-VT-*` que apliquen, en `.github/adev/policies/`.
6. La skill correspondiente: [`vt-ciclo-issue`](.github/adev/skills/vt-ciclo-issue/SKILL.md) para entregar un
   issue, [`vt-inspeccion`](.github/adev/skills/vt-inspeccion/SKILL.md) para orientarse o reportar sin efectos.
7. [`docs/`](docs): la arquitectura (arc42), los ADR, los requerimientos y el contrato de API.

## Precedencia

Cuando dos instrucciones chocan, manda la de mayor autoridad (HD-VT-GOV-001): seguridad, ley y privacidad;
después las decisiones explícitas del dueño, el plan del proyecto; después la doctrina y la arquitectura; después
los overlays, la skill elegida y las prácticas generales. Si tras aplicar este orden queda un conflicto material,
el agente se detiene y pregunta.

## Contexto del proyecto

- Repositorio privado `VECTORG99/ViajaTu`, sin licencia, y con un solo integrante.
- Stack fijo (ADR-04): Next.js (App Router) + TypeScript, FastAPI con Python 3.12 como monolito modular hexagonal,
  PostgreSQL con Alembic, y Docker/Podman Compose.
- Decisiones de arquitectura aceptadas por el dueño: `docs/adr/ADR-01` a `ADR-08`. Cambiar cualquiera requiere su
  aprobación.
- El itinerario se arma en cinco etapas (HD-VT-MOTOR-001): restricciones, filtro duro, ranking, plan heurístico y
  validación. Las restricciones duras son código determinista; el LLM, opcional y detrás de un puerto (ADR-02),
  solo ordena candidatos ya válidos. **Garantía de respaldo:** si el validador rechaza la propuesta del LLM, o si
  el LLM falla o no responde a tiempo, se entrega el plan heurístico, válido por construcción.
- Se avanza por todas las fases sin esperar aprobación en los puntos de control; el reporte de fase se publica igual
  (HD-VT-FASE-001).

## Reglas innegociables

- Se escribe en español de Chile en docs, issues, commits y PR (HD-VT-LANG-001).
- Sin mocks ni datos simulados en el producto (HD-VT-TEST-001). Los datos de ejemplo van marcados como tales.
- P4 se cifra por campo y la clave vive fuera de la base; nunca va a un LLM, a logs, a errores ni a serializaciones
  que no sean la respuesta a su dueño, y toda lectura queda auditada (HD-VT-PRIV-001).
- Sin secretos en el repositorio; solo `.env.example` con nombres de variables (HD-VT-SEC-001).
- Un módulo solo usa a otro por su capa `aplicacion`, nunca `dominio` ni `adaptadores`, ni toca sus tablas
  (HD-VT-ARCH-001).
- Commits en Conventional Commits, en español y sin atribución a agentes (HD-VT-ATTR-001).
- Cada PR se revisa con un segundo modelo y se publica con sus hallazgos corregidos o respondidos; con los checks
  en verde, el agente mergea por delegación del dueño. Sin auto-merge (HD-VT-GOV-001).

## Ciclo por issue

1. Rama `tipo/N-descripcion` desde `main` al día (HD-VT-FLOW-001).
2. Pruebas primero, contra servicios reales (HD-VT-TEST-001).
3. Commits en Conventional Commits, solo con las rutas nombradas del issue.
4. PR con `Closes #N` y las secciones «Qué cambia», «Cómo probarlo» y «Requerimientos».
5. Revisión independiente, hallazgos resueltos, checks en verde y merge con squash.
6. Reporte al dueño de lo hecho, lo verificado y lo que queda.

## Acciones que requieren aprobación del dueño

- Borrar ramas o archivos que el agente no creó.
- Cambiar cualquier ADR, incluido su estado.
- Cambiar protecciones de ramas o checks requeridos.
- Dependencias pesadas o de pago.
- Acciones destructivas o difíciles de revertir, y todo despliegue.

Ante un comando bloqueado, el agente se detiene y pide el OK explícito, sin rodearlo. El dueño puede decir «stop»:
en ese caso, el agente se detiene sin tocar nada hasta un «sigue».
