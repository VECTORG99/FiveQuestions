# Decisiones de arquitectura

Los ADR-01 a ADR-08 se registran tal como los define el informe de arquitectura (`docs/arquitectura/ViajaTu_Arquitectura_arc42_4mas1.pdf`, secciones 4 y 9). Los ocho están en estado **Aceptada** (23-oct-2026), por decisión del dueño en [#6](https://github.com/VECTORG99/ViajaTu/issues/6).

| ADR | Decisión | Estado | Issues |
|---|---|---|---|
| [ADR-01](ADR-01-monolito-modular.md) | Monolito modular en el MVP | Aceptada | [#7](https://github.com/VECTORG99/ViajaTu/issues/7), [#11](https://github.com/VECTORG99/ViajaTu/issues/11) |
| [ADR-02](ADR-02-motor-hibrido.md) | Motor de recomendación híbrido bajo un validador | Aceptada | [#24](https://github.com/VECTORG99/ViajaTu/issues/24), [#25](https://github.com/VECTORG99/ViajaTu/issues/25), [#26](https://github.com/VECTORG99/ViajaTu/issues/26), [#27](https://github.com/VECTORG99/ViajaTu/issues/27), [#28](https://github.com/VECTORG99/ViajaTu/issues/28), [#29](https://github.com/VECTORG99/ViajaTu/issues/29) |
| [ADR-03](ADR-03-cifrado-p4.md) | P4 cifrada a nivel de campo y nunca enviada a un LLM | Aceptada | [#21](https://github.com/VECTORG99/ViajaTu/issues/21), [#17](https://github.com/VECTORG99/ViajaTu/issues/17) |
| [ADR-04](ADR-04-stack.md) | Next.js, FastAPI y PostgreSQL | Aceptada | [#7](https://github.com/VECTORG99/ViajaTu/issues/7), [#8](https://github.com/VECTORG99/ViajaTu/issues/8) |
| [ADR-05](ADR-05-generacion-sincrona.md) | Generación síncrona en el MVP | Aceptada | [#30](https://github.com/VECTORG99/ViajaTu/issues/30) |
| [ADR-06](ADR-06-puertos-y-adaptadores.md) | Integraciones detrás de puertos y adaptadores | Aceptada | [#29](https://github.com/VECTORG99/ViajaTu/issues/29), [#23](https://github.com/VECTORG99/ViajaTu/issues/23) |
| [ADR-07](ADR-07-catalogo-propio.md) | Catálogo curado propio en el MVP | Aceptada | [#13](https://github.com/VECTORG99/ViajaTu/issues/13), [#14](https://github.com/VECTORG99/ViajaTu/issues/14), [#15](https://github.com/VECTORG99/ViajaTu/issues/15), [#12](https://github.com/VECTORG99/ViajaTu/issues/12) |
| [ADR-08](ADR-08-perfil-anonimo.md) | Perfil anónimo con token en el MVP | Aceptada | [#20](https://github.com/VECTORG99/ViajaTu/issues/20) |

Cambiar un ADR, incluido su estado, requiere la aprobación explícita del dueño. Ante cualquier diferencia entre un ADR y el informe, manda el informe.
