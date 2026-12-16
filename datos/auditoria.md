# Auditoría de los datos · Letralia TOP50 Babelia

Datos del 2026-12-13. 42 comprobaciones: 27 correctas, 8 con diferencias y 7 informativas. En las comprobaciones con resultado, 7734 de 7752 casos cuadran.


## La lista

| N.º | Comprobación | Casos | Cuadran | Resultado |
| --- | --- | ---: | ---: | --- |
| A1 | Los 50 puestos van del 1 al 50, sin repetidos ni huecos, y no hay títulos repetidos | 50 | 50 | correcto |
| A2 | Segunda lectura del gráfico (por separado, también con IA): el título de cada puesto coincide con la primera | 50 | 50 | correcto |
| A3 | Segunda lectura del gráfico (por separado, también con IA): el autor de cada puesto coincide con la primera | 50 | 49 | con diferencias |
| A4 | Puestos contrastados con una fuente ajena al gráfico (boletín con los diez primeros; nota de Astiberri con el 12 y el 46) Los otros 38 puestos proceden solo del gráfico. El artículo original de El País no se ha consultado. | 50 | 12 | informativo |
| A5 | Cada título leído en el gráfico existe en Todostuslibros con ese título y ese autor | 50 | 50 | correcto |

## La edición

| N.º | Comprobación | Casos | Cuadran | Resultado |
| --- | --- | ---: | ---: | --- |
| B1 | El ISBN-13 de cada edición tiene 13 cifras y su dígito de control es correcto; no hay ISBN repetidos | 50 | 50 | correcto |
| B2 | Registro oficial del ISBN (Ministerio de Cultura): el título es el mismo 8 ISBN no figuran todavía en el registro y 1 es argentino. | 41 | 41 | correcto |
| B3 | Registro oficial del ISBN: la editorial es la misma que en Todostuslibros | 41 | 41 | correcto |
| B4 | Registro oficial del ISBN: el año de edición es el mismo | 41 | 41 | correcto |
| B5 | Registro oficial del ISBN: el mes de edición es el mismo que la fecha de Todostuslibros Se usa la fecha de Todostuslibros, que es la de salida a librerías; el registro anota el mes previsto por la editorial. | 41 | 40 | con diferencias |
| B6 | Traducción: si Todostuslibros da traductor, el registro oficial da lengua de origen, y al revés Donde falta, la lengua original se ha buscado en otra fuente y está anotada en datos/curacion.csv. | 41 | 40 | con diferencias |
| B7 | REBIUN: el registro que devuelve el ISBN lleva el título del libro | 44 | 44 | correcto |

## Librerías y ventas

| N.º | Comprobación | Casos | Cuadran | Resultado |
| --- | --- | ---: | ---: | --- |
| C1 | Todostuslibros da dos cifras de disponibilidad (ficha del libro y listados): correlación de rangos entre ambas, 0,965 La de la ficha es siempre mayor (mediana 372 frente a 233). Se usa la de la ficha, que es la que la web presenta como «Disponible en N librerías»; el orden de los libros casi no cambia con la otra. | 50 | 50 | informativo |
| C2 | Listas de más vendidos de El Cultural: además del título y el autor, coincide la editorial | 27 | 27 | correcto |
| C3 | Las semanas en lista no superan las semanas que el libro lleva publicado | 27 | 27 | correcto |
| C4 | Las semanas contadas en las listas archivadas coinciden con el contador «semanas en lista» que publica El Cultural Se usa el recuento propio, que se apoya en cada lista archivada; el contador de la lista retrocede a veces de una semana a otra. | 27 | 24 | con diferencias |
| C5 | Listas semanales de El Cultural leídas de 2026 (una por semana, del 2 de enero al 11 de diciembre) | 50 | 50 | correcto |

## Bibliotecas

| N.º | Comprobación | Casos | Cuadran | Resultado |
| --- | --- | ---: | ---: | --- |
| D1 | Catálogos de bibliotecas públicas: consultas hechas (50 libros en 9 redes) y sin error | 450 | 450 | correcto |
| D2 | Registros aceptados en las redes: todos llevan el ISBN de la edición (regla de aceptación) 372 pares libro-red con registro, de 450 consultados. | 372 | 372 | informativo |
| D3 | En cada red, los ejemplares prestados no superan los ejemplares | 335 | 335 | correcto |
| D4 | El total de ejemplares y de prestados de cada libro es la suma de sus redes | 50 | 50 | correcto |
| D5 | Libros con registro en al menos una de las 9 redes públicas | 50 | 50 | informativo |

## Prensa

| N.º | Comprobación | Casos | Cuadran | Resultado |
| --- | --- | ---: | ---: | --- |
| E1 | Piezas contadas como «en el titular»: 716 nombran el título, 962 el nombre completo del autor y 50 solo su apellido Las 50 que se apoyan solo en el apellido se han leído todas (titular y medio): corresponden al autor o a su libro, aunque dos nombran a Carlos Caballé y no a la autora, Anna Caballé. El resto de titulares no se ha leído uno a uno. | 1728 | 1678 | informativo |
| E2 | No hay piezas repetidas (mismo medio y mismo titular) dentro de un libro | 2288 | 2288 | correcto |
| E3 | Todas las piezas están dentro de la ventana (1 de septiembre de 2025 a 13 de diciembre de 2026) | 2288 | 2288 | correcto |
| E4 | La medida del índice excluye las piezas de El País (59) y las publicadas desde el 12 de diciembre (11) Quedan 1659 piezas de 1728. | 1728 | 1659 | informativo |
| E5 | El recuento de prensa de cada libro en la web coincide con el recálculo desde el fichero de piezas | 50 | 50 | correcto |

## Wikipedia

| N.º | Comprobación | Casos | Cuadran | Resultado |
| --- | --- | ---: | ---: | --- |
| F1 | Autores con perfil en Letralia TOP10: su entidad de Wikidata es la misma en las dos plataformas | 30 | 29 | con diferencias |
| F2 | Año de nacimiento del autor en Wikidata plausible (entre 1930 y 2005) | 42 | 42 | correcto |
| F3 | Consultas a Wikipedia y Wikidata archivadas sin error (una respuesta 404 de vistas es un cero válido) | 746 | 745 | con diferencias |

## Reseñas (IA)

| N.º | Comprobación | Casos | Cuadran | Resultado |
| --- | --- | ---: | ---: | --- |
| G1 | Enlaces de reseñas, listas y premios que responden y nombran el libro o al autor | 164 | 155 | con diferencias |
| G2 | Reseñas con firma: el apellido del crítico anotado por la IA aparece en la página archivada | 103 | 102 | con diferencias |
| G3 | Reseñas cuya dirección web lleva fecha: coincide con la fecha anotada por la IA | 39 | 39 | correcto |
| G4 | No hay una misma dirección anotada dos veces como reseña | 135 | 135 | correcto |

## Goodreads

| N.º | Comprobación | Casos | Cuadran | Resultado |
| --- | --- | ---: | ---: | --- |
| H1 | Fichas de Goodreads archivadas: el autor de la ficha es el del libro (regla de aceptación) Solo 7 libros: el sitio bloqueó la consulta automática tres veces y no se ha esquivado. | 7 | 7 | informativo |

## Índice y web

| N.º | Comprobación | Casos | Cuadran | Resultado |
| --- | --- | ---: | ---: | --- |
| I1 | ICQ²A recalculado de forma independiente desde el CSV publicado: mismo valor para cada libro | 50 | 50 | correcto |
| I2 | Puesto por el ICQ²A recalculado: igual al publicado (se admite un puesto de diferencia por el redondeo a cuatro decimales del CSV) | 50 | 50 | correcto |
| I3 | La diferencia con Babelia es el puesto en Babelia menos el puesto por el índice | 50 | 50 | correcto |
| I4 | Las tres proporciones de cada libro están entre 0 y 1 y todos los libros tienen dato en las seis medidas | 50 | 50 | correcto |
| I5 | Cada ficha lleva sus 15 fuentes en el control de confianza, todas con nivel asignado | 50 | 50 | correcto |
| I6 | Respuesta original archivada de Todostuslibros, Google Noticias y Open Library para cada libro | 150 | 150 | correcto |
| I7 | Cifras de la portada recalculadas: piezas de prensa con titular (1728) y enlaces comprobados (155 de 164) | 2 | 2 | correcto |

## Diferencias, una a una

- **A3** (Segunda lectura del gráfico (por separado, también con IA): el autor de cada puesto coincide con la primera):
  - n.º 46: el segundo lector no pudo leer el autor en la cubierta («ilegible»); el nombre consta en la nota de su editorial
- **B5** (Registro oficial del ISBN: el mes de edición es el mismo que la fecha de Todostuslibros):
  - n.º 45 «El ángel de la Inteligencia Ar»: registro 03/2026, librerías 2026-08-26
- **B6** (Traducción: si Todostuslibros da traductor, el registro oficial da lengua de origen, y al revés):
  - n.º 11 «Era todo el mismo hueco»: traductor «Ander Izagirre», lengua de origen en el registro «»
- **C4** (Las semanas contadas en las listas archivadas coinciden con el contador «semanas en lista» que publica El Cultural):
  - n.º 17 «Historias de fantasmas»: 20 semanas contadas, contador de la lista 17
  - n.º 18 «Tío grande»: 6 semanas contadas, contador de la lista 7
  - n.º 20 «La chica más lista que conozco»: 15 semanas contadas, contador de la lista 14
- **F1** (Autores con perfil en Letralia TOP10: su entidad de Wikidata es la misma en las dos plataformas):
  - n.º 7 Andrea Abreu: enlazado por nombre exacto (su perfil de TOP10 no tiene identificador de Wikidata)
- **G1** (Enlaces de reseñas, listas y premios que responden y nombran el libro o al autor):
  - Cuadernos del CILHA (Universidad Nacional de Cuyo) (n.º 4): responde, pero no nombra el libro
  - Ex-Ante (n.º 6): la página no se deja leer
  - New Statesman (n.º 6): la página no se deja leer
  - Perú21 (n.º 9): la página no se deja leer
  - New Statesman (n.º 17): la página no se deja leer
  - Telecinco (n.º 23): la página no se deja leer
  - laSexta (Rediseño) (n.º 24): la página no se deja leer
  - Sapiens (n.º 37): responde, pero no nombra el libro
  - Buenos Aires Herald (n.º 22): la página no se deja leer
- **G2** (Reseñas con firma: el apellido del crítico anotado por la IA aparece en la página archivada):
  - Diari de Tarragona (ACN), n.º 9: «ACN»
