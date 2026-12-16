# Letralia TOP50 Babelia

**Los 50 mejores libros de 2026 según Babelia, medidos uno a uno** · *Babelia's 50 best books of 2026, measured one by one*

Versión 0.2 (beta) · datos del 13 de diciembre de 2026

Sitio estático que mide la atención que recibió cada uno de los 50 libros de la lista de Babelia (El País, 12-12-2026) en librerías, listas de ventas, prensa y bibliotecas, construye un índice sintético (ICQ²A) y lo compara con el orden de los críticos. La correlación de rangos entre los dos órdenes es ρ = 0,65.

*A static site measuring the attention each of the 50 books on Babelia's list received from bookshops, bestseller lists, the press and libraries, with a composite index (ICQ²A) compared against the critics' ranking.*

- **Web**: https://letralia.github.io/letralia-top50-babelia/
- **DOI de la web / Website DOI**: https://doi.org/10.5281/zenodo.25281444
- **Datos / Data**: https://doi.org/10.5281/zenodo.25280529
- **Proyecto / Project**: LETRAL-IA, [letralia.eu](https://letralia.eu) · [Letralia TOP10](https://letralia.github.io/letralia-top10/es/index.html)

> Investigación independiente del proyecto LETRAL-IA. No está vinculada a El País ni a Babelia ni cuenta con su aval; la lista de Babelia se cita como objeto de estudio y sus derechos son de sus titulares.
> *Independent research by the LETRAL-IA project. Not affiliated with or endorsed by El País or Babelia; the Babelia list is quoted as the object of study.*

## Autoría / Authors

- Daniel Torres-Salinas, Universidad de Granada
- Ana Gallego Cuiñas, Universidad de Granada

Proyecto de I+D+i LETRAL-IA «Tecnologías del escritor: producción, circulación y recepción de la cultura literaria en la era de la inteligencia artificial» (PID2023-152400OB-I00), financiado por MICIU/AEI/10.13039/501100011033 y por FEDER, UE.

## Qué hay en este repositorio

| Ruta | Contenido |
| --- | --- |
| `index.html`, `libro.html`, `comparacion.html`, `metodo.html`, `acerca.html` | Las páginas. Todo lo pinta `assets/app.js`. |
| `assets/` | Código, estilos y logotipo. |
| `datos/` | Los datos en CSV (`diccionario.csv` describe cada columna) y los ficheros `.js` que lee la web. |
| `codigo/` | Los programas de recogida y cálculo. |

No necesita compilación ni servidor. Los programas de `codigo/` necesitan las respuestas originales de las fuentes, que no se redistribuyen: sirven para ver el procedimiento y para repetir la recogida.

## El índice ICQ²A / The ICQ²A index

Adapta a los libros el IFQ²A-index (Torres-Salinas, Moreno-Torres, Delgado-López-Cózar y Herrera, 2011, *Scientometrics* 88(3), 771-786, https://doi.org/10.1007/s11192-011-0418-6).

- **QN (volumen)** = ∛(librerías · piezas de prensa · bibliotecas)
- **QL (intensidad)** = ∛(% de semanas entre los más vendidos · % de prensa en medios de referencia · tasa de préstamo)
- **ICQ²A = QN × QL**

Cada medida se divide por el máximo de los 50. A los recuentos se les suma 1 y las proporciones se estiman con la regla de Laplace, (k + 1) / (n + 2). No cuentan las piezas de El País ni nada posterior al 11-12-2026. La selección de las seis medidas es una propuesta de esta versión beta.

## Límites / Limitations

- La lista se leyó del gráfico publicado (dos lecturas por separado, hechas con IA); el artículo de El País no se consultó.
- No hay medida de lectura social: Goodreads bloqueó la consulta automática, no se forzó y sus datos no se usan.
- Las bibliotecas públicas son nueve redes autonómicas, no toda España: las cifras son un mínimo.
- Las reseñas, otras listas y premios son una muestra parcial localizada con IA; el juicio y el resumen los redactó la IA y no los han validado personas.
- De Google Noticias se publican recuentos, no los titulares: las condiciones de su canal no permiten republicarlos.
- El panel de 11 medios de referencia se eligió a la vista de los más frecuentes en el conjunto; otro panel daría otras proporciones.
- Los datos son del 13-12-2026; no recogen el efecto de la publicación de la lista.

## Licencia / Licence

[CC BY-NC-ND 4.0](https://creativecommons.org/licenses/by-nc-nd/4.0/). Los datos de terceros (catálogos, listas, prensa) siguen siendo de sus titulares. Ver [`LICENSE`](LICENSE).

## Cómo citar / How to cite

Torres-Salinas, D. y Gallego Cuiñas, A. (2026). Letralia TOP50 Babelia: los 50 mejores libros de 2026 según Babelia, medidos con indicadores cultumétricos [plataforma web], versión 0.2. Proyecto LETRAL-IA, Universidad de Granada. Zenodo. https://doi.org/10.5281/zenodo.25281444

## Uso de inteligencia artificial / Use of AI

Letralia TOP50 Babelia es una idea del equipo, que aportó el marco (la cultumetría crítica y los criterios del proyecto LETRAL-IA), eligió como base del índice el IFQ²A-index, definió qué debía ofrecer la web, dirigió el desarrollo y decidió su publicación. El equipo es el único responsable del contenido.

Se ha desarrollado con la asistencia de modelos de Anthropic (Claude), a través de Claude Code, en diciembre de 2026: programaron la recogida, los cálculos, la auditoría y la web, redactaron los textos, propusieron las seis medidas del índice y localizaron las reseñas, otras listas y premios, con el juicio y el resumen de cada reseña (marcados como tales). Las cifras de los indicadores salen de las respuestas de cada fuente, no de un modelo de lenguaje.
