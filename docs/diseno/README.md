# Prototipo de pantallas · ficha

Fuente: [`FiveQuestions_Prototipo_pantallas.pdf`](FiveQuestions_Prototipo_pantallas.pdf), 25 páginas del 15-oct-2026: portada, 12 pantallas móviles (390 × 844) y 12 de escritorio (1440 px de ancho). El PDF tiene texto vectorial: los colores, fuentes y tamaños de esta ficha se extrajeron del archivo, no de una captura. Ante cualquier diferencia, manda el PDF.

Precios, restaurantes y alojamientos aparecen como marcadores por completar: `[precio]`, `[restaurante]`, `[alojamiento]` y `[total]`. En el producto esos valores vienen de la API real y del catálogo.

## Flujo

| # | Pantalla | Móvil | Escritorio | Contenido y comportamiento |
|---|---|---|---|---|
| 1 | Inicio | p. 2 | p. 14 | «Tu viaje a Valdivia en 5 preguntas»; resume lo que se va a preguntar; botón «Empezar»; «No necesitas crear una cuenta». |
| 2 | Días del viaje («Antes de empezar») | p. 3 | p. 15 | 1, 2, 3, 4 y 5+ días. «Continuar» queda desactivado con «Elige una opción para continuar» hasta elegir. |
| 3 | P1 personas | p. 4 | p. 16 | Solo yo · Dos personas · De 3 a 5 personas · 6 o más. «Cuenta a todo el grupo, incluidos niños». |
| 4 | P2 presupuesto | p. 5 | p. 17 | $ Hasta $150.000 · $$ Entre $150.000 y $400.000 · $$$ Entre $400.000 y $800.000 · $$$$ Más de $800.000. «Para todo el grupo y todos los días, sin contar el viaje hasta Valdivia». |
| 5 | P3 actividades | p. 6 | p. 18 | Naturaleza (selva valdiviana y miradores) · Río y navegación (paseos en bote y costanera) · Historia y cultura (fuertes, museos y barrios) · Comida y cerveza (mercado fluvial y cervecerías). «El itinerario le dará prioridad». |
| 6 | P4 salud | p. 7 | p. 19 | Aviso: «Solo usamos esta respuesta para dejar fuera actividades y comidas que no les convienen. Se guarda cifrada y no se comparte». No, nadie · Movilidad reducida · Evitar esfuerzo intenso · Alergia alimentaria · Prefiero no decirlo. «Si hay más de una, elige la que más limita lo que pueden hacer». |
| 7 | P5 motivo | p. 8 | p. 20 | Descansar · Aventura · En familia con niños · Escapada en pareja · Trabajo y tiempo libre. Botón «Ver resumen». |
| 8 | Resumen | p. 9 | p. 21 | Cada respuesta con «Cambiar»; botón «Ver mi itinerario». |
| 9 | Generando, en curso | p. 10 | p. 22 | Cuatro pasos con estado hecho, en curso o pendiente: «Filtramos por presupuesto y tamaño del grupo», «Dejamos fuera lo que no conviene a tu salud», «Ordenamos según lo que quieren hacer», «Revisamos que todo cuadre». |
| 10 | Generando, listo | p. 11 | p. 23 | «Tu itinerario está listo» y botón «Ver mi itinerario». |
| 11 | Itinerario, día 1 | p. 12 | p. 24 | Días y personas; chips con la actividad, la dieta, el motivo y, en escritorio, el presupuesto; total estimado frente al máximo, con barra y «Dentro de tu presupuesto»; aviso de dieta; pestañas por día; tarjetas con hora, precio o «Sin costo», título, descripción y «Por qué»; «Cambiar respuestas». |
| 12 | Itinerario, día 2 | p. 13 | p. 25 | Igual que el día 1, con la pestaña «Día 2» activa. |

Los cuatro pasos de la pantalla de generación corresponden a las etapas del motor: filtrado duro por presupuesto y capacidad (RN-5Q-02, RN-5Q-03), exclusiones de salud (RN-5Q-04, RN-5Q-05), ranking (RN-5Q-06) y validación (arc42 §5.2).

## Tokens visuales

### Color

| Token | Hex | Uso observado |
|---|---|---|
| Río | `#00796F` | Cabeceras, botón principal, barra de progreso, opción elegida y enlace «Cambiar». |
| Coral | `#FF6F61` | Chips de respuestas e insignia «Valdivia». |
| Naranja | `#FF7A45` | Estado «Dentro de tu presupuesto». |
| Texto | `#2D2D2D` | Títulos, texto principal y pestaña activa. |
| Texto secundario | `#636363` | Subtítulos, descripciones, horas, «Elige una opción para continuar» y texto del botón desactivado. |
| Gris de controles | `#8F8F8F` | Bordes de radios sin elegir y otros elementos no textuales; el prototipo no lo usa como texto. |
| Fondo | `#F7F7F7` | Fondo de página. |
| Superficie | `#FFFFFF` | Tarjetas y opciones. |
| Borde | `#E6E6E6` | Bordes, pista de la barra de progreso y botón desactivado. |
| Tinte coral | `#FFE6E3` | Círculos de los íconos de las opciones. |
| Tinte naranja | `#FFF0E8` | Avisos de privacidad y de dieta; fondo de los íconos del itinerario. |
| Tinte río | `#E3F4F2` | Fondo de la opción elegida. |

### Tipografía

Poppins Bold y Regular, embebidas en el PDF. Tamaños en el móvil, convertidos a px CSS (el PDF usa 0,75 pt por px):

| Elemento | Tamaño | Peso |
|---|---|---|
| Título de inicio | 32 px | Bold |
| Título del itinerario | 26 px | Bold |
| Título de pregunta | 24 px | Bold |
| Marca en el inicio | 20 px | Bold |
| Títulos de sección y del día | 18 px | Bold |
| Botones, opciones y títulos de tarjeta | 16 px | Bold |
| Texto principal y subtítulos | 15 a 16 px | Regular |
| Progreso, avisos y enlaces de cabecera | 14 px | Bold o Regular |
| Descripciones y chips | 13 px | Regular o Bold |
| Estado «Dentro de tu presupuesto» | 12 px | Bold |

### Componentes

- **Botón principal**: píldora de ancho completo en móvil, fondo río y texto blanco Bold. Desactivado: fondo `#E6E6E6` y texto `#636363`.
- **Opción**: tarjeta blanca con borde, ícono en un círculo tinte coral, título Bold, descripción opcional y radio a la derecha. Elegida: fondo tinte río, borde río y radio relleno con check.
- **Progreso**: barra río sobre `#E6E6E6` bajo la cabecera, con «Pregunta n de 5» y flecha para volver.
- **Chip**: píldora coral con texto oscuro Bold.
- **Aviso**: caja tinte naranja con ícono y texto.
- **Pestañas por día**: píldoras; la activa con fondo `#2D2D2D` y texto blanco, la inactiva con borde.
- **Tarjeta de ítem**: ícono sobre tinte naranja, hora Bold, precio a la derecha, título Bold, descripción y «Por qué:» en Bold.
- **Escritorio**: contenido centrado. El itinerario usa una columna lateral (total, aviso y «Cambiar respuestas») y una grilla de dos tarjetas por fila.

### Contraste (WCAG 2.1, calculado con los hex)

| Par | Contraste | AA para texto normal (4,5:1) |
|---|---|---|
| Blanco sobre río | 5,30:1 | Cumple. |
| Texto sobre coral | 5,05:1 | Cumple. |
| Blanco sobre coral | 2,73:1 | No cumple. El prototipo usa texto oscuro sobre coral y así debe quedar. |
| Texto sobre naranja | 5,33:1 | Cumple. |
| Texto sobre fondo | 12,86:1 | Cumple. |
| Texto secundario sobre fondo | 5,61:1 | Cumple. |
| Texto secundario sobre superficie | 6,01:1 | Cumple. |
| Texto secundario sobre tinte río (opción elegida) | 5,29:1 | Cumple. |
| Texto secundario sobre borde (botón desactivado) | 4,81:1 | Cumple. |
| Río sobre superficie | 5,30:1 | Cumple. |
| Río sobre tinte río | 4,66:1 | Cumple. |
| Gris de controles sobre superficie | 3,23:1 | Basta para elementos no textuales (3:1, criterio 1.4.11); no sirve para texto. |
| Gris de controles sobre fondo | 3,02:1 | Igual que el anterior: solo para bordes e íconos. |

La web recalcula estos contrastes en cada prueba (`apps/web/src/estilos/tokens.test.ts`).

Estos datos alimentan los tokens de [#32](https://github.com/VECTORG99/FiveQuestions/issues/32) y las pantallas de [#34](https://github.com/VECTORG99/FiveQuestions/issues/34) y [#35](https://github.com/VECTORG99/FiveQuestions/issues/35).

## Brechas del prototipo

| Brecha | Issue |
|---|---|
| El itinerario muestra «Sin gluten», pero P4 solo ofrece «Alergia alimentaria»: no hay pantalla para elegir el alérgeno. | [#17](https://github.com/VECTORG99/FiveQuestions/issues/17) |
| «5+ días», «Más de $800.000», «De 3 a 5 personas» y «6 o más» no traen el número que necesita el motor. | [#16](https://github.com/VECTORG99/FiveQuestions/issues/16) |
| No hay estado para cuando ningún plan cabe en el presupuesto. | [#43](https://github.com/VECTORG99/FiveQuestions/issues/43) |
| No hay pantallas de error ni de itinerario desactualizado. | [#38](https://github.com/VECTORG99/FiveQuestions/issues/38), [#35](https://github.com/VECTORG99/FiveQuestions/issues/35) |
