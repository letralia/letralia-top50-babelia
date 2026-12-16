# -*- coding: utf-8 -*-
"""12 · Paquete para publicar en GitHub Pages y en Zenodo. No modifica web/ ni datos/.

Escribe en publicacion/ (que se rehace en cada ejecución, salvo la carpeta .git del repositorio):
  github_letralia-top50-babelia/   la web pública, sus datos y el código
  zenodo_datos/                    los datos con su diccionario, el README, la auditoría y el código
  *.zip                            las dos carpetas comprimidas

Lo que NO se publica: las respuestas originales de las fuentes (crudo/), el gráfico de Babelia, y los titulares y
enlaces de Google Noticias (las condiciones de su canal RSS no permiten republicarlos): de la prensa se publican los
recuentos por libro, medio y mes, y el enlace a la búsqueda.

Uso: python 12_paquete_publicacion.py [--doi-datos 10.5281/zenodo.NNN] [--doi-web 10.5281/zenodo.NNN]
"""
import argparse, collections, csv, io, json, os, re, shutil, urllib.parse, zipfile
from _comun import RAIZ, DATOS, WEB, lee_csv

VERSION = "0.2"
FECHA = "2026-12-16"
ORG, REPO = "letralia", "letralia-top50-babelia"
WEB_URL = "https://%s.github.io/%s/" % (ORG, REPO)
REPO_URL = "https://github.com/%s/%s" % (ORG, REPO)
TITULO = "Letralia TOP50 Babelia: los 50 mejores libros de 2026 según Babelia, medidos con indicadores cultumétricos"
AUTORES = [("Torres-Salinas", "Daniel", "0000-0001-8790-3314"), ("Gallego Cuiñas", "Ana", "0000-0002-7270-1135")]
AFIL = "Universidad de Granada"
FINANCIA = ("Proyecto de I+D+i LETRAL-IA «Tecnologías del escritor: producción, circulación y recepción de la cultura literaria en la "
            "era de la inteligencia artificial» (PID2023-152400OB-I00), financiado por MICIU/AEI/10.13039/501100011033 y por FEDER, UE.")
AVISO = ("Investigación independiente del proyecto LETRAL-IA. No está vinculada a El País ni a Babelia ni cuenta con su aval; "
         "la lista de Babelia se cita como objeto de estudio y sus derechos son de sus titulares.")
AVISO_EN = ("Independent research by the LETRAL-IA project. Not affiliated with or endorsed by El País or Babelia; the Babelia list is "
            "quoted as the object of study.")

PUB = os.path.join(RAIZ, "publicacion")
GH = os.path.join(PUB, "github_" + REPO)
ZE = os.path.join(PUB, "zenodo_datos")

# ------------------------------------------------------------------ diccionario de columnas (todas han de estar)
COMUNES = {
    "puesto_babelia": "Puesto del libro en la lista de Babelia (1 a 50).",
    "titulo": "Título del libro, como figura en la lista.",
    "url": "Dirección de la página de donde sale el dato.",
    "fecha": "Fecha (AAAA-MM-DD).",
    "medio": "Medio de comunicación o institución.",
    "verificacion": "Cómo vio la pieza la búsqueda asistida por IA: pagina_leida (se abrió la página) o resultado_busqueda (solo el buscador).",
    "estado_enlace": "Comprobación posterior del enlace: comprobado_titulo, comprobado_autor, sin_mencion o no_comprobable.",
    "ambito": "es (prensa en español sobre la edición española) o internacional (sobre el original).",
    "isbn": "ISBN-13 de la edición.",
    "autor": "Autor del libro.",
}
DICC = {
    "libros.csv": ("Un libro por fila: índice ICQ²A, comparación con Babelia y todas las medidas.", {
        "editorial": "Editorial de la edición española.", "fecha_publicacion": "Fecha de salida a librerías (Todostuslibros).",
        "traduccion": "1 si la edición lleva traductor.", "lengua_original": "Lengua original, solo en traducciones (registro del ISBN, Todostuslibros o curación).",
        "icq2a": "Índice sintético ICQ²A, de 0 a 100 (QN × QL).", "icq2a_puesto": "Puesto entre los 50 por el ICQ²A.",
        "qn": "Dimensión cuantitativa (volumen), de 0 a 100: media geométrica de librerías, prensa y bibliotecas, normalizadas por el máximo.",
        "ql": "Dimensión cualitativa (intensidad), de 0 a 100: media geométrica de ventas, prensa de referencia y tasa de préstamo, normalizadas por el máximo.",
        "diferencia_babelia_menos_icq2a": "Puesto en Babelia menos puesto por el índice; positivo si los datos ponen el libro más arriba.",
        "clase": "coinciden (5 puestos o menos), datos_arriba o critica_arriba.",
        "puesto_minimo_variantes": "Mejor puesto por datos al quitar una a una las seis medidas.", "puesto_maximo_variantes": "Peor puesto por datos al quitar una a una las seis medidas.",
        "cuadrante": "A (QN y QL sobre la media), B (solo QN), C (solo QL), D (ninguna).",
        "librerias": "Librerías con el libro disponible según la ficha de Todostuslibros.",
        "prensa_piezas": "Piezas de Google Noticias con el libro o el autor en el titular, sin El País y hasta el 11-12-2026 (la medida del índice).",
        "prensa_medios": "Medios distintos de esas piezas.", "bibliotecas_con_el_libro": "Bibliotecas públicas de ocho redes más centros de REBIUN con el libro.",
        "prensa_referencia_piezas": "De esas piezas, las publicadas en el panel de 11 medios de referencia.",
        "prensa_referencia_proporcion": "Proporción en medios de referencia, con la regla de Laplace: (k + 1) / (n + 2).",
        "prestamo_tasa": "Ejemplares prestados sobre ejemplares en bibliotecas públicas, con la regla de Laplace.",
        "ventas_semanas": "Semanas de 2026 en las listas de más vendidos de El Cultural.",
        "ventas_proporcion_semanas": "Semanas en lista sobre semanas publicado, con la regla de Laplace.",
        "publicas_ejemplares": "Ejemplares en las redes de bibliotecas públicas con ejemplares legibles.",
        "publicas_prestados": "De esos ejemplares, los que estaban prestados el día de la consulta.",
        "publicas_redes_con_registro": "Redes autonómicas (de 9) con registro del libro.",
        "rebiun_centros": "Centros universitarios y de investigación (REBIUN) con ejemplar.",
        "wikipedia_autor_vistas_es_2026": "Vistas del artículo del autor en Wikipedia en español, enero-noviembre de 2026.",
        "wikipedia_autor_vistas_todas_lenguas_2026": "Vistas del artículo del autor en todas las lenguas, enero-noviembre de 2026.",
        "gd_valoraciones": "Valoraciones en Goodreads (GD) de la obra; solo 7 libros.",
        "ventas_mejor_puesto": "Mejor puesto en las listas de El Cultural.", "top100_librerias_puesto": "Puesto en los 100 más vendidos de Todostuslibros (semana del 30-11 al 07-12-2026).",
        "prensa_piezas_total_titular": "Todas las piezas con el libro o el autor en el titular, incluidas El País y las posteriores a la lista.",
        "prensa_piezas_el_pais": "De ellas, las de El País.", "resenas_localizadas": "Piezas localizadas por la búsqueda asistida (muestra parcial).",
        "criticas_valoradas": "Reseñas con juicio asignado por la IA.", "criticas_positivas": "Reseñas con juicio positivo asignado por la IA.",
        "otras_listas": "Apariciones localizadas en otras listas.", "premios_obra": "Premios de la obra localizados.",
        "en_cabeza": "Medidas del índice en las que está entre los diez primeros (lib, pre, bib, ven, ref, tpr), separadas por «|».",
        "autor_en_letralia_top10": "1 si el autor tiene perfil en Letralia TOP10.",
        "fuentes_con_dato": "Fuentes (de 15) con dato.", "fuentes_confianza_alta": "Fuentes con confianza alta.",
    }),
    "ediciones.csv": ("Ediciones identificadas en Todostuslibros; principal = 1 es la que se mide.", {
        "principal": "1 si es la edición usada en los indicadores.", "titulo_edicion": "Título de la edición en el catálogo.",
        "autor_edicion": "Autor en el catálogo.", "editorial": "Editorial según el catálogo.", "coleccion": "Colección.",
        "traductor": "Traductor o traductores.", "ilustracion": "Ilustración.", "paginas": "Páginas.", "encuadernacion": "Formato.",
        "idioma": "Lengua de la edición.", "pais": "País de publicación.", "precio": "Precio en euros.",
        "librerias_ficha": "Librerías según la ficha del libro (la medida usada).", "librerias_listado": "Librerías según los listados de búsqueda (cifra más baja).",
    }),
    "bibliotecas_publicas.csv": ("Cada libro en cada red autonómica de bibliotecas públicas consultada.", {
        "red": "Código de la red.", "red_nombre": "Comunidad autónoma.", "via": "isbn (registro con el ISBN de la edición) o no_encontrado.",
        "registros": "Registros con ese ISBN.", "ejemplares": "Ejemplares (vacío si la red no deja leerlos).",
        "prestados": "Ejemplares prestados el día de la consulta.", "bibliotecas": "Bibliotecas distintas con ejemplar.",
    }),
    "ventas_semanas.csv": ("Cada aparición de un libro en las listas semanales de más vendidos de El Cultural en 2026.", {
        "semana": "Fecha de la lista.", "categoria": "Categoría de la lista.", "puesto": "Puesto esa semana.",
        "semana_anterior": "Puesto la semana anterior que publica la lista.", "semanas_en_lista": "Contador que publica la lista.",
        "editorial_lista": "Editorial según la lista.", "fecha_consulta": "Fecha y hora de la consulta.",
    }),
    "prensa_medios.csv": ("Recuento de piezas de Google Noticias por libro, medio y mes (sin titulares ni enlaces).", {
        "mes": "AAAA-MM.", "piezas_titular": "Piezas con el libro o el autor en el titular.",
        "piezas_indice": "De ellas, las que cuentan para el índice (sin El País y hasta el 11-12-2026).",
        "panel_referencia": "1 si el medio está en el panel de 11 medios de referencia.", "el_pais": "1 si es El País.",
    }),
    "resenas.csv": ("Reseñas, entrevistas y noticias localizadas con una búsqueda web asistida por IA. Muestra parcial, no validada por personas.", {
        "tipo_medio": "Tipo de medio.", "tipo": "reseña, entrevista, reportaje, adelanto o noticia.", "autor_resena": "Firma de la pieza.",
        "titular": "Titular de la pieza.", "juicio_ia": "Juicio asignado por la IA: positiva, mixta, negativa, no_valorativa o sin_determinar.",
        "resumen_ia": "Resumen redactado por la IA; vacío si la página no se abrió.",
    }),
    "otras_listas.csv": ("Apariciones en otras listas de mejores libros, localizadas con la búsqueda asistida.", {
        "lista": "Nombre de la lista.", "puesto": "Puesto, si la lista es ordenada.",
    }),
    "premios.csv": ("Premios de la obra localizados con la búsqueda asistida.", {
        "premio": "Premio.", "anio": "Año.", "resultado": "ganador o finalista.",
    }),
}


def escribe(ruta, filas, columnas):
    with open(ruta, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=columnas, extrasaction="raise")
        w.writeheader(); w.writerows(filas)


def conjunto(T):
    """Las tablas publicables, a partir de datos/ y de top50.json."""
    L = T["libros"]
    titulo = {b["pos"]: b["titulo"] for b in L}
    out = collections.OrderedDict()
    libros = lee_csv("top50.csv")
    out["libros.csv"] = (libros, list(libros[0].keys()))
    ren = {"pos": "puesto_babelia", "titulo_ttl": "titulo_edicion", "autor_ttl": "autor_edicion", "editorial_ficha": "editorial", "fecha_iso": "fecha",
           "traduccion": "traductor", "librerias": "librerias_listado"}
    cols = ["pos", "titulo", "autor", "principal", "isbn", "titulo_ttl", "autor_ttl", "editorial_ficha", "coleccion", "fecha_iso", "traduccion", "ilustracion",
            "paginas", "encuadernacion", "idioma", "pais", "precio", "librerias_ficha", "librerias", "url"]
    filas = [{ren.get(c, c): r.get(c, "") for c in cols} for r in lee_csv("01_ediciones.csv") if r.get("isbn")]
    out["ediciones.csv"] = (filas, [ren.get(c, c) for c in cols])
    bp = lee_csv("05b_redes_publicas.csv")
    out["bibliotecas_publicas.csv"] = (bp, list(bp[0].keys()))
    cols = ["pos", "titulo", "semana", "categoria", "puesto", "semana_anterior", "semanas_en_lista", "editorial_lista", "url", "fecha_consulta"]
    filas = [{("puesto_babelia" if c == "pos" else c): r.get(c, "") for c in cols} for r in lee_csv("01d_vendidos_cultural_semanas.csv") if r.get("pos")]
    out["ventas_semanas.csv"] = (filas, ["puesto_babelia"] + cols[1:])
    cnt = collections.OrderedDict()
    for b in L:
        for x in b["prensa"]["items"]:
            if not x["tit"]:
                continue
            k = (b["pos"], x["m"], x["f"][:7])
            c = cnt.setdefault(k, {"puesto_babelia": b["pos"], "titulo": titulo[b["pos"]], "medio": x["m"], "mes": x["f"][:7], "piezas_titular": 0,
                                   "piezas_indice": 0, "panel_referencia": int(x["ref"]), "el_pais": int(x["ep"])})
            c["piezas_titular"] += 1
            c["piezas_indice"] += int((not x["ep"]) and x["ant"])
    filas = sorted(cnt.values(), key=lambda r: (r["puesto_babelia"], r["mes"], r["medio"]))
    out["prensa_medios.csv"] = (filas, ["puesto_babelia", "titulo", "medio", "mes", "piezas_titular", "piezas_indice", "panel_referencia", "el_pais"])
    cols = ["puesto_babelia", "titulo", "medio", "tipo_medio", "tipo", "autor_resena", "fecha", "titular", "url", "ambito", "juicio_ia", "resumen_ia", "verificacion", "estado_enlace"]
    ren = {"valoracion": "juicio_ia", "nota": "resumen_ia", "enlace": "estado_enlace"}
    filas = [dict({ren.get(k, k): v for k, v in x.items()}, puesto_babelia=b["pos"], titulo=b["titulo"]) for b in L for x in b["resenas"]]
    out["resenas.csv"] = (filas, cols)
    cols = ["puesto_babelia", "titulo", "lista", "medio", "puesto", "fecha", "url", "ambito", "verificacion", "estado_enlace"]
    filas = [dict({ren.get(k, k): v for k, v in x.items()}, puesto_babelia=b["pos"], titulo=b["titulo"]) for b in L for x in b["listas"]]
    out["otras_listas.csv"] = (filas, cols)
    cols = ["puesto_babelia", "titulo", "premio", "anio", "resultado", "url", "verificacion", "estado_enlace"]
    filas = [dict({ren.get(k, k): v for k, v in x.items()}, puesto_babelia=b["pos"], titulo=b["titulo"]) for b in L for x in b["premios"]]
    out["premios.csv"] = (filas, cols)
    return out


def escribe_conjunto(carpeta, tablas):
    faltan, dicc = [], []
    for nombre, (filas, cols) in tablas.items():
        propias = DICC[nombre][1]
        for c in cols:
            d = propias.get(c) or COMUNES.get(c)
            if not d:
                faltan.append("%s:%s" % (nombre, c))
            dicc.append({"fichero": nombre, "columna": c, "descripcion": d or ""})
        escribe(os.path.join(carpeta, nombre), filas, cols)
    if faltan:
        raise SystemExit("Columnas sin descripción: " + ", ".join(faltan))
    escribe(os.path.join(carpeta, "diccionario.csv"), dicc, ["fichero", "columna", "descripcion"])
    return dicc


def web_publica(T, A, cfg):
    """Copia web/ quitando titulares y enlaces de Google Noticias."""
    os.makedirs(os.path.join(GH, "assets"), exist_ok=True)
    os.makedirs(os.path.join(GH, "datos"), exist_ok=True)
    for n in os.listdir(os.path.join(WEB, "assets")):
        shutil.copy(os.path.join(WEB, "assets", n), os.path.join(GH, "assets", n))
    for n in os.listdir(WEB):
        if n.endswith(".html"):
            h = open(os.path.join(WEB, n), encoding="utf-8").read()
            h = h.replace('<meta name="robots" content="noindex">\n', "").replace("Prototipo del proyecto LETRAL-IA.", "Proyecto LETRAL-IA.")
            h = h.replace('<script src="datos/top50.js"></script>', '<script src="datos/publicacion.js"></script>\n<script src="datos/top50.js"></script>')
            open(os.path.join(GH, n), "w", encoding="utf-8", newline="\n").write(h)
    T = json.loads(json.dumps(T))
    for b in T["libros"]:
        p = b["prensa"]
        medios = collections.OrderedDict()
        solo_texto = 0
        for x in p.pop("items"):
            if not x["tit"]:
                solo_texto += 1
                continue
            c = medios.setdefault(x["m"], {"m": x["m"], "n": 0, "ni": 0, "desde": x["f"], "hasta": x["f"], "ref": x["ref"], "ep": x["ep"]})
            c["n"] += 1; c["ni"] += int((not x["ep"]) and x["ant"])
            c["desde"] = min(c["desde"], x["f"]); c["hasta"] = max(c["hasta"], x["f"])
        p["medios_lista"] = sorted(medios.values(), key=lambda c: (-c["n"], c["m"]))
        p["solo_texto"] = solo_texto
        busca = "https://news.google.com/search?q=%s&hl=es&gl=ES&ceid=ES:es" % urllib.parse.quote_plus(p["consulta"])
        p["consulta_url"] = busca
        for f in b["fuentes"]:
            if f["id"] == "pr":
                f["url"] = busca
    with open(os.path.join(GH, "datos", "top50.js"), "w", encoding="utf-8", newline="\n") as f:
        f.write("window.TOP50 = " + json.dumps(T, ensure_ascii=False, separators=(",", ":")) + ";\n")
    shutil.copy(os.path.join(WEB, "datos", "auditoria.js"), os.path.join(GH, "datos", "auditoria.js"))
    with open(os.path.join(GH, "datos", "publicacion.js"), "w", encoding="utf-8", newline="\n") as f:
        f.write("window.TOP50_PUB = " + json.dumps(cfg, ensure_ascii=False) + ";\n")
    with open(os.path.join(GH, ".nojekyll"), "w", newline="\n") as f:
        f.write("\n")   # GitHub no admite subir ficheros vacíos desde la web


def cita(doi):
    return ("Torres-Salinas, D. y Gallego Cuiñas, A. (2026). Letralia TOP50 Babelia: los 50 mejores libros de 2026 según Babelia, medidos con "
            "indicadores cultumétricos [plataforma web], versión %s. Proyecto LETRAL-IA, Universidad de Granada. %s" % (VERSION, ("Zenodo. https://doi.org/" + doi) if doi else WEB_URL))


def cita_datos(doi):
    return ("Torres-Salinas, D. y Gallego Cuiñas, A. (2026). Letralia TOP50 Babelia: datos de los 50 mejores libros de 2026 según Babelia "
            "[Dataset], versión %s. Proyecto LETRAL-IA. Zenodo.%s" % (VERSION, (" https://doi.org/" + doi) if doi else ""))


METODO = """## El índice ICQ²A / The ICQ²A index

Adapta a los libros el IFQ²A-index (Torres-Salinas, Moreno-Torres, Delgado-López-Cózar y Herrera, 2011, *Scientometrics* 88(3), 771-786, https://doi.org/10.1007/s11192-011-0418-6).

- **QN (volumen)** = ∛(librerías · piezas de prensa · bibliotecas)
- **QL (intensidad)** = ∛(% de semanas entre los más vendidos · % de prensa en medios de referencia · tasa de préstamo)
- **ICQ²A = QN × QL**

Cada medida se divide por el máximo de los 50. A los recuentos se les suma 1 y las proporciones se estiman con la regla de Laplace, (k + 1) / (n + 2). No cuentan las piezas de El País ni nada posterior al 11-12-2026. La selección de las seis medidas es una propuesta de esta versión beta.
"""

LIMITES = """## Límites / Limitations

- La lista se leyó del gráfico publicado (dos lecturas por separado, hechas con IA); el artículo de El País no se consultó.
- Goodreads bloqueó la consulta automática y no se forzó: solo hay dato de 7 libros.
- Las bibliotecas públicas son nueve redes autonómicas, no toda España: las cifras son un mínimo.
- Las reseñas, otras listas y premios son una muestra parcial localizada con IA; el juicio y el resumen los redactó la IA y no los han validado personas.
- De Google Noticias se publican recuentos, no los titulares: las condiciones de su canal no permiten republicarlos.
- El panel de 11 medios de referencia se eligió a la vista de los más frecuentes en el conjunto; otro panel daría otras proporciones.
- Los datos son del 13-12-2026; no recogen el efecto de la publicación de la lista.
"""

IA = """## Uso de inteligencia artificial / Use of AI

La recogida, los programas, el cálculo, la auditoría y la web se han hecho con la asistencia de modelos de Anthropic (Claude) a través de Claude Code, en diciembre de 2026. La IA también localizó las reseñas, listas y premios y redactó su juicio y resumen (marcados como tales). Las cifras de los indicadores salen de las respuestas de cada fuente, no de un modelo de lenguaje. Los autores son los responsables del contenido.
"""

# El README de Zenodo conserva el texto del registro publicado; el de GitHub sigue el de «Acerca de».
IA_WEB = """## Uso de inteligencia artificial / Use of AI

Letralia TOP50 Babelia es una idea del equipo, que aportó el marco (la cultumetría crítica y los criterios del proyecto LETRAL-IA), eligió como base del índice el IFQ²A-index, definió qué debía ofrecer la web, dirigió el desarrollo y decidió su publicación. El equipo es el único responsable del contenido.

Se ha desarrollado con la asistencia de modelos de Anthropic (Claude), a través de Claude Code, en diciembre de 2026: programaron la recogida, los cálculos, la auditoría y la web, redactaron los textos, propusieron las seis medidas del índice y localizaron las reseñas, otras listas y premios, con el juicio y el resumen de cada reseña (marcados como tales). Las cifras de los indicadores salen de las respuestas de cada fuente, no de un modelo de lenguaje.
"""


def readme_github(doi_web, doi_datos, R):
    c = R["comparacion"]
    return """# Letralia TOP50 Babelia

**Los 50 mejores libros de 2026 según Babelia, medidos uno a uno** · *Babelia's 50 best books of 2026, measured one by one*

Versión %s (beta) · datos del 13 de diciembre de 2026

Sitio estático que mide la atención que recibió cada uno de los 50 libros de la lista de Babelia (El País, 12-12-2026) en librerías, listas de ventas, prensa y bibliotecas, construye un índice sintético (ICQ²A) y lo compara con el orden de los críticos. La correlación de rangos entre los dos órdenes es ρ = %s.

*A static site measuring the attention each of the 50 books on Babelia's list received from bookshops, bestseller lists, the press and libraries, with a composite index (ICQ²A) compared against the critics' ranking.*

- **Web**: %s
%s%s- **Proyecto / Project**: LETRAL-IA, [letralia.eu](https://letralia.eu) · [Letralia TOP10](https://letralia.github.io/letralia-top10/es/index.html)

> %s
> *%s*

## Autoría / Authors

- Daniel Torres-Salinas, Universidad de Granada
- Ana Gallego Cuiñas, Universidad de Granada

%s

## Qué hay en este repositorio

| Ruta | Contenido |
| --- | --- |
| `index.html`, `libro.html`, `comparacion.html`, `metodo.html`, `acerca.html` | Las páginas. Todo lo pinta `assets/app.js`. |
| `assets/` | Código, estilos y logotipo. |
| `datos/` | Los datos en CSV (`diccionario.csv` describe cada columna) y los ficheros `.js` que lee la web. |
| `codigo/` | Los programas de recogida y cálculo. |

No necesita compilación ni servidor. Los programas de `codigo/` necesitan las respuestas originales de las fuentes, que no se redistribuyen: sirven para ver el procedimiento y para repetir la recogida.

%s
%s
## Licencia / Licence

[CC BY-NC-ND 4.0](https://creativecommons.org/licenses/by-nc-nd/4.0/). Los datos de terceros (catálogos, listas, prensa) siguen siendo de sus titulares. Ver [`LICENSE`](LICENSE).

## Cómo citar / How to cite

%s

%s""" % (VERSION, ("%.2f" % c["rho"]).replace(".", ","), WEB_URL,
         ("- **DOI de la web / Website DOI**: https://doi.org/%s\n" % doi_web) if doi_web else "",
         ("- **Datos / Data**: https://doi.org/%s\n" % doi_datos) if doi_datos else "",
         AVISO, AVISO_EN, FINANCIA, METODO, LIMITES, cita(doi_web), IA_WEB)


def readme_zenodo(tablas, dicc, doi_datos, R):
    partes = ["# Letralia TOP50 Babelia: datos\n", "Versión %s (beta) · datos del 13 de diciembre de 2026 · web: %s\n" % (VERSION, WEB_URL),
              "Datos de los 50 mejores libros de 2026 según Babelia (El País, 12-12-2026): su presencia en librerías, listas de ventas, prensa, bibliotecas y otras fuentes, el índice sintético ICQ²A y su comparación con el orden de Babelia.\n",
              "> %s\n" % AVISO, "## Autoría\n", "- Daniel Torres-Salinas, Universidad de Granada\n- Ana Gallego Cuiñas, Universidad de Granada\n\n" + FINANCIA + "\n",
              "## Ficheros\n", "| Fichero | Filas | Contenido |\n| --- | ---: | --- |\n" + "\n".join("| `%s` | %d | %s |" % (n, len(f), DICC[n][0]) for n, (f, c) in tablas.items()) +
              "\n| `diccionario.csv` | %d | Descripción de cada columna. |\n| `auditoria.md` | | Las 42 comprobaciones de los datos y sus diferencias. |\n| `codigo.zip` | | Programas de recogida y cálculo. |\n" % len(dicc),
              "CSV en UTF-8 con coma como separador y punto decimal. Una celda vacía significa «sin dato»; no es un cero.\n",
              METODO, LIMITES, "## Columnas\n"]
    for n in tablas:
        partes.append("### %s\n\n| Columna | Descripción |\n| --- | --- |\n" % n + "\n".join("| `%s` | %s |" % (d["columna"], d["descripcion"].replace("|", "\\|")) for d in dicc if d["fichero"] == n) + "\n")
    partes += ["## Licencia\n\nCC BY-NC-ND 4.0. Los datos de terceros siguen siendo de sus titulares.\n", "## Cómo citar\n\n" + cita_datos(doi_datos) + "\n",
               "## Publicaciones relacionadas\n\n- Atlas cultumétrico de la ficción editada en España, 2001-2025: https://doi.org/10.5281/zenodo.25002350\n"
               "- LETRAL-IA Knowledge Graph: https://doi.org/10.5281/zenodo.24389467\n- LETRAL-IA Dataset: https://doi.org/10.5281/zenodo.24387853\n"
               "- Letralia TOP10, datos: https://doi.org/10.5281/zenodo.25079749\n- Gallego Cuiñas, A., Torres-Salinas, D. y Arroyo-Machado, W. (2027). Cultumetría crítica. De Gruyter. https://doi.org/10.1515/9783112226995\n"
               "- IFQ²A-index: https://doi.org/10.1007/s11192-011-0418-6\n", IA]
    return "\n".join(partes)


LICENCIA = """Letralia TOP50 Babelia
Copyright (c) 2026 Daniel Torres-Salinas y Ana Gallego Cuiñas, Universidad de Granada.
Proyecto LETRAL-IA (PID2023-152400OB-I00).

El contenido propio de este repositorio (código, textos, diseño y compilación de datos) se distribuye con la licencia
Creative Commons Reconocimiento-NoComercial-SinObraDerivada 4.0 Internacional (CC BY-NC-ND 4.0).

Puedes copiarlo y redistribuirlo en cualquier medio o formato, tal como está, con estas condiciones:
  - Reconocimiento: cita la autoría y la fuente, enlaza la licencia e indica si has hecho cambios.
  - NoComercial: no puedes usarlo con fines comerciales.
  - SinObraDerivada: si lo remezclas, transformas o creas a partir de él, no puedes difundir el resultado.

Proyecto de investigación sin ánimo de lucro y sin ninguna intención comercial.

No cubre los contenidos de terceros que se citan o de los que proceden las cifras (la lista de Babelia, los catálogos de
librerías y bibliotecas, las listas de ventas, los titulares de las reseñas citadas, Goodreads, Wikipedia y Wikidata), ni
los logotipos, que pertenecen a sus titulares.

Resumen de la licencia: https://creativecommons.org/licenses/by-nc-nd/4.0/deed.es
Texto legal completo:   https://creativecommons.org/licenses/by-nc-nd/4.0/legalcode.es

---

The original contents of this repository (code, texts, design and data compilation) are licensed under CC BY-NC-ND 4.0:
https://creativecommons.org/licenses/by-nc-nd/4.0/legalcode.en
Third-party material and logos belong to their owners and are not covered by this licence.
"""


def zenodo_json(doi_datos):
    d = {"title": TITULO, "upload_type": "software",
         "description": "<p>Código, datos y contenido de la web Letralia TOP50 Babelia (versión beta), que mide la atención recibida por los 50 mejores libros de 2026 según Babelia y la compara con el orden de los críticos mediante el índice sintético ICQ²A. Web: <a href=\"%s\">%s</a>.</p><p>%s</p><p>%s</p>" % (WEB_URL, WEB_URL, AVISO, FINANCIA),
         "version": VERSION, "creators": [{"name": "%s, %s" % (a, n), "affiliation": AFIL, "orcid": o} for a, n, o in AUTORES],
         "license": "cc-by-nc-nd-4.0", "access_right": "open", "language": "spa",
         "keywords": ["cultumetría", "libros", "Babelia", "indicadores", "índice sintético", "bibliotecas", "lectura", "España"],
         "related_identifiers": [{"identifier": "10.5281/zenodo.25002350", "relation": "isSupplementTo", "scheme": "doi"},
                                 {"identifier": "10.1007/s11192-011-0418-6", "relation": "cites", "scheme": "doi"},
                                 {"identifier": "10.1515/9783112226995", "relation": "cites", "scheme": "doi"}]}
    if doi_datos:
        d["related_identifiers"].append({"identifier": doi_datos, "relation": "requires", "scheme": "doi"})
    return d


def citation_cff(doi_web, doi_datos):
    y = ['cff-version: 1.2.0', 'message: "Si usas Letralia TOP50 Babelia, cítalo así. / Please cite as below."', 'type: software',
         'title: "%s"' % TITULO, 'version: "%s"' % VERSION, 'date-released: %s' % FECHA, 'license: CC-BY-NC-ND-4.0']
    if doi_web:
        y.append('doi: "%s"' % doi_web)
    y += ['url: "%s"' % WEB_URL, 'repository-code: "%s"' % REPO_URL, 'authors:']
    for a, n, o in AUTORES:
        y += ['  - family-names: "%s"' % a, '    given-names: "%s"' % n, '    affiliation: "%s"' % AFIL, '    orcid: "https://orcid.org/%s"' % o]
    if doi_datos:
        y += ['identifiers:', '  - type: doi', '    value: "%s"' % doi_datos, '    description: "Datos en Zenodo / Data in Zenodo"']
    return "\n".join(y) + "\n"


def codigo(destino_zip=None, destino_dir=None):
    src = os.path.join(RAIZ, "scripts")
    nombres = sorted(n for n in os.listdir(src) if n.endswith(".py"))
    if destino_dir:
        os.makedirs(destino_dir, exist_ok=True)
        for n in nombres:
            shutil.copy(os.path.join(src, n), os.path.join(destino_dir, n))
    if destino_zip:
        with zipfile.ZipFile(destino_zip, "w", zipfile.ZIP_DEFLATED) as z:
            for n in nombres:
                z.write(os.path.join(src, n), "codigo/" + n)


def limpia(carpeta):
    """borra el contenido sin tocar .git"""
    os.makedirs(carpeta, exist_ok=True)
    for n in os.listdir(carpeta):
        if n == ".git":
            continue
        p = os.path.join(carpeta, n)
        shutil.rmtree(p) if os.path.isdir(p) else os.remove(p)


def revisa(carpeta):
    """ni rutas locales, ni correo personal, ni enlaces del canal de Google Noticias"""
    malos = []
    patrones = {"ruta local": r"C:[\\/]+Users", "correo": r"[A-Za-z0-9._%+-]+@(gmail|hotmail|outlook|ugr)\.[a-z]+", "enlace RSS de Google": r"news\.google\.com/rss/articles"}
    for raiz, dirs, fich in os.walk(carpeta):
        dirs[:] = [d for d in dirs if d != ".git"]
        for n in fich:
            if n.endswith((".png", ".jpg", ".zip")):
                continue
            t = open(os.path.join(raiz, n), encoding="utf-8", errors="replace").read()
            for que, p in patrones.items():
                if re.search(p, t) and n != "12_paquete_publicacion.py":
                    malos.append("%s en %s" % (que, os.path.relpath(os.path.join(raiz, n), carpeta)))
    return malos


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--doi-datos", default="")
    a.add_argument("--doi-web", default="")
    args = a.parse_args()
    T = json.load(open(os.path.join(DATOS, "top50.json"), encoding="utf-8"))
    A = json.load(open(os.path.join(DATOS, "auditoria.json"), encoding="utf-8"))
    cfg = {"version": VERSION, "fecha": FECHA, "web": WEB_URL, "repo": REPO_URL, "doiDatos": args.doi_datos, "doiWeb": args.doi_web,
           "cita": cita(args.doi_web), "citaDatos": cita_datos(args.doi_datos), "aviso": AVISO}
    limpia(GH); limpia(ZE)
    tablas = conjunto(T)
    web_publica(T, A, cfg)
    dicc = escribe_conjunto(os.path.join(GH, "datos"), tablas)
    escribe_conjunto(ZE, tablas)
    shutil.copy(os.path.join(DATOS, "auditoria.md"), os.path.join(GH, "datos", "auditoria.md"))
    shutil.copy(os.path.join(DATOS, "auditoria.md"), os.path.join(ZE, "auditoria.md"))
    codigo(destino_dir=os.path.join(GH, "codigo"))
    codigo(destino_zip=os.path.join(ZE, "codigo.zip"))

    def pon(ruta, texto):
        with open(ruta, "w", encoding="utf-8", newline="\n") as f:
            f.write(texto)
    pon(os.path.join(GH, "README.md"), readme_github(args.doi_web, args.doi_datos, T["resumen"]))
    pon(os.path.join(GH, "LICENSE"), LICENCIA)
    pon(os.path.join(GH, "CITATION.cff"), citation_cff(args.doi_web, args.doi_datos))
    pon(os.path.join(GH, ".zenodo.json"), json.dumps(zenodo_json(args.doi_datos), ensure_ascii=False, indent=2) + "\n")
    pon(os.path.join(ZE, "README.md"), readme_zenodo(tablas, dicc, args.doi_datos, T["resumen"]))

    malos = revisa(GH) + revisa(ZE)
    if malos:
        raise SystemExit("Revisar antes de publicar:\n  " + "\n  ".join(malos))
    for carpeta, nombre in ((GH, REPO + "_web.zip"), (ZE, REPO + "_zenodo_datos.zip")):
        with zipfile.ZipFile(os.path.join(PUB, nombre), "w", zipfile.ZIP_DEFLATED) as z:
            for raiz, dirs, fich in os.walk(carpeta):
                dirs[:] = [d for d in dirs if d != ".git"]
                for n in fich:
                    p = os.path.join(raiz, n)
                    z.write(p, os.path.relpath(p, carpeta))
    for n, (f, c) in tablas.items():
        print("%-26s %5d filas %2d columnas" % (n, len(f), len(c)))
    print("diccionario", len(dicc), "· zenodo:", len(os.listdir(ZE)), "ficheros · revisión sin incidencias")


if __name__ == "__main__":
    main()
