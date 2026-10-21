# apps/web

Web de FiveQuestions en Next.js (App Router) con TypeScript (ADR-04): una sola aplicación adaptable a móvil y escritorio, sin app nativa (RNF-14).

Consume la API real a través de un cliente tipado que se genera desde el contrato OpenAPI publicado en `docs/api`. El código del producto no lleva datos simulados (HD-FQ-TEST-001).

## Plan

| Issue | Qué agrega |
|---|---|
| [#8](https://github.com/VECTORG99/FiveQuestions/issues/8) | Proyecto Next.js con TypeScript, ESLint, Vitest y una página vacía (F1). |
| [#32](https://github.com/VECTORG99/FiveQuestions/issues/32) | Tokens del Design System: paleta río, coral y naranja, y Poppins (F6). |
| [#33](https://github.com/VECTORG99/FiveQuestions/issues/33) | Cliente de API tipado desde el OpenAPI (F6). |
| [#34](https://github.com/VECTORG99/FiveQuestions/issues/34), [#35](https://github.com/VECTORG99/FiveQuestions/issues/35) | Pantallas del prototipo (F6). |
| [#36](https://github.com/VECTORG99/FiveQuestions/issues/36) | e2e con Playwright contra el stack real y auditoría con axe (F6). |

Las pantallas de referencia están en `docs/diseno/FiveQuestions_Prototipo_pantallas.pdf`.
