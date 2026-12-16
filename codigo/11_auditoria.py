# -*- coding: utf-8 -*-
"""11 · Auditoría de los datos. Se ejecuta después de 10_indicadores.py.

Cada comprobación compara un dato con una segunda fuente, con la respuesta archivada de la fuente o con un
recálculo independiente. No corrige nada: deja constancia de cuántos casos se comprobaron, cuántos cuadran
y cuáles no, para que quien revise sepa dónde mirar.
Salida: datos/auditoria.json, datos/auditoria.md, web/datos/auditoria.js
"""
import csv, glob, hashlib, json, math, os, re
from _comun import DATOS, CRUDO, WEB, lee_csv, norm, isbn13, texto_plano

A = []


def anota(bloque, id_, que, comprobados, correctos, detalle=None, nota="", tipo="comprobación"):
    estado = "informativo" if tipo == "informativo" else ("correcto" if comprobados == correctos else "con diferencias")
    A.append({"bloque": bloque, "id": id_, "que": que, "comprobados": comprobados, "correctos": correctos, "estado": estado,
              "detalle": detalle or [], "nota": nota})
    print("%-4s %-16s %3s/%-3s  %s%s" % (id_, estado, correctos, comprobados, que[:80], ("  ← " + "; ".join(detalle)[:140]) if detalle else ""))


def lee(nombre):
    p = os.path.join(DATOS, nombre)
    return lee_csv(nombre) if os.path.exists(p) else []


def crudo(fuente, clave):
    p = os.path.join(CRUDO, fuente, clave + ".txt")
    return open(p, encoding="utf-8").read() if os.path.exists(p) else ""


def titulo_base(t):
    t = re.sub(r"(?i)^(.*),\s*(el|la|los|las|un|una)$", r"\2 \1", t.strip())
    return norm(t.split(":")[0].split(". ")[0])


def mismo_titulo(a, b):
    a, b = titulo_base(a), titulo_base(b)
    return bool(a) and bool(b) and (a == b or a.startswith(b + " ") or b.startswith(a + " "))


def main():
    T = json.load(open(os.path.join(DATOS, "top50.json"), encoding="utf-8"))
    L = T["libros"]; R = T["resumen"]
    lista = {int(r["pos"]): r for r in lee("00_lista_babelia.csv")}
    eds = {int(r["pos"]): r for r in lee("01_ediciones.csv") if r["principal"] == "1"}

    # ------------------------------------------------------------------ A · la lista
    pos = sorted(lista)
    anota("La lista", "A1", "Los 50 puestos van del 1 al 50, sin repetidos ni huecos, y no hay títulos repetidos", 50,
          sum(1 for i, p in enumerate(pos, 1) if p == i) if len({norm(r["titulo"]) for r in lista.values()}) == 50 else 0)
    p2 = os.path.join(DATOS, "00_segunda_lectura.json")
    if os.path.exists(p2):
        seg = {int(x["pos"]): x for x in json.load(open(p2, encoding="utf-8"))["lecturas"]}
        ok_t = [p for p in pos if mismo_titulo(lista[p]["titulo"], seg[p]["titulo"])]
        ok_a = [p for p in pos if norm(lista[p]["autor"]) == norm(seg[p]["autor"])]
        anota("La lista", "A2", "Segunda lectura del gráfico (por separado, también con IA): el título de cada puesto coincide con la primera", 50, len(ok_t),
              ["n.º %d: «%s» frente a «%s»" % (p, lista[p]["titulo"], seg[p]["titulo"]) for p in pos if p not in ok_t])
        anota("La lista", "A3", "Segunda lectura del gráfico (por separado, también con IA): el autor de cada puesto coincide con la primera", 50, len(ok_a),
              ["n.º %d: el segundo lector no pudo leer el autor en la cubierta («%s»); el nombre consta en la nota de su editorial" % (p, seg[p]["autor"]) if seg[p]["autor"].lower() == "ilegible"
               else "n.º %d: «%s» frente a «%s»" % (p, lista[p]["autor"], seg[p]["autor"]) for p in pos if p not in ok_a])
    anota("La lista", "A4", "Puestos contrastados con una fuente ajena al gráfico (boletín con los diez primeros; nota de Astiberri con el 12 y el 46)", 50, 12,
          nota="Los otros 38 puestos proceden solo del gráfico. El artículo original de El País no se ha consultado.", tipo="informativo")
    ok = [p for p in pos if mismo_titulo(eds[p]["titulo_ttl"], lista[p]["titulo"]) and
          sum(1 for w in [w for w in norm(lista[p]["autor"]).split() if len(w) >= 3] if w in norm(eds[p]["autor_ttl"]).split()) >= min(2, len([w for w in norm(lista[p]["autor"]).split() if len(w) >= 3]))]
    anota("La lista", "A5", "Cada título leído en el gráfico existe en Todostuslibros con ese título y ese autor", 50, len(ok),
          ["n.º %d: «%s» / %s" % (p, eds[p]["titulo_ttl"], eds[p]["autor_ttl"]) for p in pos if p not in ok])

    # ------------------------------------------------------------------ B · la edición
    def dc(i13):
        s = sum(int(c) * (1 if k % 2 == 0 else 3) for k, c in enumerate(i13[:12]))
        return (10 - s % 10) % 10 == int(i13[12])
    isb = {p: isbn13(eds[p]["isbn"]) for p in pos}
    anota("La edición", "B1", "El ISBN-13 de cada edición tiene 13 cifras y su dígito de control es correcto; no hay ISBN repetidos", 50,
          sum(1 for p in pos if len(isb[p]) == 13 and dc(isb[p])) if len(set(isb.values())) == 50 else 0)
    of = {int(r["pos"]): r for r in lee("01c_isbn_oficial.csv")}
    con = [p for p in pos if of.get(p, {}).get("of_via") == "isbn"]
    ok = [p for p in con if mismo_titulo(of[p]["of_titulo"], lista[p]["titulo"])]
    anota("La edición", "B2", "Registro oficial del ISBN (Ministerio de Cultura): el título es el mismo", len(con), len(ok),
          ["n.º %d: «%s»" % (p, of[p]["of_titulo"]) for p in con if p not in ok],
          nota="%d ISBN no figuran todavía en el registro y 1 es argentino." % (50 - len(con) - 1))

    def edit_ok(a, b):
        quita = {"editorial", "ediciones", "editores", "libros", "sa", "sl", "sau", "slu", "sll", "s", "a", "u", "l", "grupo", "del", "de", "la"}
        x, y = set(norm(a).split()) - quita, set(norm(b).split()) - quita
        ja, jb = "".join(sorted(x)), "".join(sorted(y))
        pa, pb = norm(a).replace(" ", ""), norm(b).replace(" ", "")   # «K.O.» y «KO» son la misma editorial
        return bool(x & y) or (len(min(pa, pb, key=len)) >= 5 and (pa[:8] == pb[:8]))
    ok = [p for p in con if edit_ok(of[p]["of_editorial"], eds[p]["editorial_ficha"])]
    anota("La edición", "B3", "Registro oficial del ISBN: la editorial es la misma que en Todostuslibros", len(con), len(ok),
          ["n.º %d: «%s» frente a «%s»" % (p, of[p]["of_editorial"], eds[p]["editorial_ficha"]) for p in con if p not in ok])
    ok = [p for p in con if of[p]["of_anio"] == eds[p]["fecha_iso"][:4]]
    anota("La edición", "B4", "Registro oficial del ISBN: el año de edición es el mismo", len(con), len(ok),
          ["n.º %d: %s frente a %s" % (p, of[p]["of_anio"], eds[p]["fecha_iso"][:4]) for p in con if p not in ok])
    conm = [p for p in con if re.match(r"\d\d/\d{4}$", of[p].get("of_fecha_edicion", ""))]
    ok = [p for p in conm if of[p]["of_fecha_edicion"] == "%s/%s" % (eds[p]["fecha_iso"][5:7], eds[p]["fecha_iso"][:4])]
    anota("La edición", "B5", "Registro oficial del ISBN: el mes de edición es el mismo que la fecha de Todostuslibros", len(conm), len(ok),
          ["n.º %d «%s»: registro %s, librerías %s" % (p, lista[p]["titulo"][:30], of[p]["of_fecha_edicion"], eds[p]["fecha_iso"]) for p in conm if p not in ok],
          nota="Se usa la fecha de Todostuslibros, que es la de salida a librerías; el registro anota el mes previsto por la editorial.")
    ok = [p for p in con if bool(eds[p]["traduccion"].strip()) == bool(of[p].get("of_lengua_traduccion", "").strip())]
    anota("La edición", "B6", "Traducción: si Todostuslibros da traductor, el registro oficial da lengua de origen, y al revés", len(con), len(ok),
          ["n.º %d «%s»: traductor «%s», lengua de origen en el registro «%s»" % (p, lista[p]["titulo"][:30], eds[p]["traduccion"], of[p].get("of_lengua_traduccion", "")) for p in con if p not in ok],
          nota="Donde falta, la lengua original se ha buscado en otra fuente y está anotada en datos/curacion.csv.")
    rb = {int(r["pos"]): r for r in lee("04_rebiun.csv")}
    con_rb = [p for p in pos if rb.get(p, {}).get("rb_via") == "isbn"]
    ok = [p for p in con_rb if titulo_base(lista[p]["titulo"]) in norm(texto_plano(crudo("rebiun", "isbn_" + isb[p])))]
    anota("La edición", "B7", "REBIUN: el registro que devuelve el ISBN lleva el título del libro", len(con_rb), len(ok),
          ["n.º %d «%s»" % (p, lista[p]["titulo"]) for p in con_rb if p not in ok])

    # ------------------------------------------------------------------ C · librerías y ventas
    import pandas as pd
    df = pd.DataFrame([{"a": int(eds[p]["librerias_ficha"]), "b": int(eds[p]["librerias"])} for p in pos])
    rho = round(float(df["a"].corr(df["b"], method="spearman")), 3)
    anota("Librerías y ventas", "C1", "Todostuslibros da dos cifras de disponibilidad (ficha del libro y listados): correlación de rangos entre ambas, %s" % str(rho).replace(".", ","), 50, 50,
          nota="La de la ficha es siempre mayor (mediana %d frente a %d). Se usa la de la ficha, que es la que la web presenta como «Disponible en N librerías»; el orden de los libros casi no cambia con la otra." % (df["a"].median(), df["b"].median()),
          tipo="informativo")
    sem = [r for r in lee("01d_vendidos_cultural_semanas.csv") if r.get("pos")]
    con_v = sorted({int(r["pos"]) for r in sem})
    por = {p: [r for r in sem if int(r["pos"]) == p] for p in con_v}
    ok = [p for p in con_v if all(edit_ok(r["editorial_lista"], eds[p]["editorial_ficha"]) for r in por[p])]
    anota("Librerías y ventas", "C2", "Listas de más vendidos de El Cultural: además del título y el autor, coincide la editorial", len(con_v), len(ok),
          ["n.º %d «%s»: «%s» frente a «%s»" % (p, lista[p]["titulo"][:30], por[p][0]["editorial_lista"], eds[p]["editorial_ficha"]) for p in con_v if p not in ok])
    bl = {b["pos"]: b for b in L}
    ok = [p for p in con_v if bl[p]["ventas"]["semanas"] <= bl[p]["semanas_mercado"] + 1]
    anota("Librerías y ventas", "C3", "Las semanas en lista no superan las semanas que el libro lleva publicado", len(con_v), len(ok),
          ["n.º %d «%s»: %d semanas en lista, %d publicado" % (p, lista[p]["titulo"][:30], bl[p]["ventas"]["semanas"], bl[p]["semanas_mercado"]) for p in con_v if p not in ok])
    ok = [p for p in con_v if bl[p]["ventas"]["semanas"] == bl[p]["ventas"]["contador"]]
    anota("Librerías y ventas", "C4", "Las semanas contadas en las listas archivadas coinciden con el contador «semanas en lista» que publica El Cultural", len(con_v), len(ok),
          ["n.º %d «%s»: %d semanas contadas, contador de la lista %d" % (p, lista[p]["titulo"][:30], bl[p]["ventas"]["semanas"], bl[p]["ventas"]["contador"]) for p in con_v if p not in ok],
          nota="Se usa el recuento propio, que se apoya en cada lista archivada; el contador de la lista retrocede a veces de una semana a otra.")
    n_listas = len(glob.glob(os.path.join(CRUDO, "elcultural_vendidos", "semana_2026*.txt")))
    anota("Librerías y ventas", "C5", "Listas semanales de El Cultural leídas de 2026 (una por semana, del 2 de enero al 11 de diciembre)", 50, n_listas)

    # ------------------------------------------------------------------ D · bibliotecas públicas
    filas = lee("05b_redes_publicas.csv")
    con_r = [r for r in filas if r["via"] in ("isbn", "titulo_e_isbn")]
    anota("Bibliotecas", "D1", "Catálogos de bibliotecas públicas: consultas hechas (50 libros en 9 redes) y sin error", 450, sum(1 for r in filas if r["via"] != "error"),
          ["%s, n.º %s" % (r["red_nombre"], r["puesto_babelia"]) for r in filas if r["via"] == "error"][:12])
    anota("Bibliotecas", "D2", "Registros aceptados en las redes: todos llevan el ISBN de la edición (regla de aceptación)", len(con_r), len(con_r),
          nota="%d pares libro-red con registro, de 450 consultados." % len(con_r), tipo="informativo")
    lee_ej = [r for r in con_r if r["ejemplares"] != ""]
    ok = [r for r in lee_ej if int(r["prestados"]) <= int(r["ejemplares"])]
    anota("Bibliotecas", "D3", "En cada red, los ejemplares prestados no superan los ejemplares", len(lee_ej), len(ok))
    ok = [b for b in L if (b["publicas"]["ejemplares"] or 0) == sum(x["ejemplares"] or 0 for x in b["publicas"]["redes"])
          and (b["publicas"]["prestados"] or 0) == sum(x["prestados"] or 0 for x in b["publicas"]["redes"])]
    anota("Bibliotecas", "D4", "El total de ejemplares y de prestados de cada libro es la suma de sus redes", 50, len(ok))
    sin = [b for b in L if not b["publicas"]["redes_con_registro"]]
    anota("Bibliotecas", "D5", "Libros con registro en al menos una de las 9 redes públicas", 50, 50 - len(sin), ["n.º %d «%s»" % (b["pos"], b["titulo"]) for b in sin], tipo="informativo")

    # ------------------------------------------------------------------ E · prensa
    pz = [r for r in lee("03_prensa.csv")]
    tit = [r for r in pz if r["en_titular"] == "1"]
    ct = cn = ca = 0
    for r in tit:
        Lr = lista[int(r["pos"])]
        tt = norm(r["titular"])
        if titulo_base(Lr["titulo"]) in tt:
            ct += 1
        elif norm(Lr["autor"]) in tt:
            cn += 1
        else:
            ca += 1
    anota("Prensa", "E1", "Piezas contadas como «en el titular»: %d nombran el título, %d el nombre completo del autor y %d solo su apellido" % (ct, cn, ca), len(tit), ct + cn,
          nota="Las %d que se apoyan solo en el apellido se han leído todas (titular y medio): corresponden al autor o a su libro, aunque dos nombran a Carlos Caballé y no a la autora, Anna Caballé. El resto de titulares no se ha leído uno a uno." % ca, tipo="informativo")
    claves = [(r["pos"], norm(r["medio"]), norm(r["titular"])) for r in pz]
    anota("Prensa", "E2", "No hay piezas repetidas (mismo medio y mismo titular) dentro de un libro", len(claves), len(set(claves)))
    ok = [r for r in pz if "2025-09-01" <= r["fecha"] <= R["fecha_datos"]]
    anota("Prensa", "E3", "Todas las piezas están dentro de la ventana (1 de septiembre de 2025 a 13 de diciembre de 2026)", len(pz), len(ok))
    ind = [r for r in tit if r["el_pais"] == "0" and r["antes_lista"] == "1"]
    anota("Prensa", "E4", "La medida del índice excluye las piezas de El País (%d) y las publicadas desde el 12 de diciembre (%d)" % (
        sum(1 for r in tit if r["el_pais"] == "1"), sum(1 for r in tit if r["antes_lista"] == "0")), len(tit), len(ind),
          nota="Quedan %d piezas de %d." % (len(ind), len(tit)), tipo="informativo")
    ok = [b for b in L if b["v"]["pre"] == sum(1 for r in ind if int(r["pos"]) == b["pos"])]
    anota("Prensa", "E5", "El recuento de prensa de cada libro en la web coincide con el recálculo desde el fichero de piezas", 50, len(ok))

    # ------------------------------------------------------------------ F · Wikipedia
    con_t = [b for b in L if b["t10"]["via"] == "wikidata"]
    anota("Wikipedia", "F1", "Autores con perfil en Letralia TOP10: su entidad de Wikidata es la misma en las dos plataformas", sum(1 for b in L if b["t10"]["url"]), len(con_t),
          ["n.º %d %s: enlazado por nombre exacto (su perfil de TOP10 no tiene identificador de Wikidata)" % (b["pos"], b["autor"]) for b in L if b["t10"]["url"] and b["t10"]["via"] != "wikidata"])
    con_n = [b for b in L if b["wiki"]["a_nacimiento"]]
    ok = [b for b in con_n if 1930 <= int(b["wiki"]["a_nacimiento"]) <= 2005]
    anota("Wikipedia", "F2", "Año de nacimiento del autor en Wikidata plausible (entre 1930 y 2005)", len(con_n), len(ok), ["n.º %d %s: %s" % (b["pos"], b["autor"], b["wiki"]["a_nacimiento"]) for b in con_n if b not in ok])
    fallos = 0
    for f in glob.glob(os.path.join(CRUDO, "wikimedia", "*.meta.json")):
        m = json.load(open(f, encoding="utf-8"))
        if m.get("http") not in (200, 404) and not os.path.basename(f).startswith("wds_"):
            fallos += 1
    n_wm = len(glob.glob(os.path.join(CRUDO, "wikimedia", "*.meta.json")))
    anota("Wikipedia", "F3", "Consultas a Wikipedia y Wikidata archivadas sin error (una respuesta 404 de vistas es un cero válido)", n_wm, n_wm - fallos)

    # ------------------------------------------------------------------ G · reseñas localizadas con IA
    res = lee("08_resenas.csv"); lis = lee("08_listas.csv"); pre = lee("08_premios.csv")
    todos = res + lis + pre
    ok = [r for r in todos if r["enlace"].startswith("comprobado")]
    anota("Reseñas (IA)", "G1", "Enlaces de reseñas, listas y premios que responden y nombran el libro o al autor", len(todos), len(ok),
          ["%s (n.º %s): %s" % (r.get("medio") or r.get("premio") or r.get("lista"), r["pos"], {"no_comprobable": "la página no se deja leer", "sin_mencion": "responde, pero no nombra el libro"}.get(r["enlace"], r["enlace"])) for r in todos if not r["enlace"].startswith("comprobado")])
    con_f, ok_f, mal = 0, 0, []
    for r in res:
        if r["autor_resena"].strip() and r["enlace"].startswith("comprobado"):
            h = crudo("enlaces_resenas", hashlib.md5(r["url"].encode("utf-8")).hexdigest()[:16])
            if h:
                con_f += 1
                ap = [w for w in norm(r["autor_resena"]).split() if len(w) >= 4]
                if ap and all(w in norm(texto_plano(h)).split() for w in ap[-1:]):
                    ok_f += 1
                else:
                    mal.append("%s, n.º %s: «%s»" % (r["medio"], r["pos"], r["autor_resena"]))
    anota("Reseñas (IA)", "G2", "Reseñas con firma: el apellido del crítico anotado por la IA aparece en la página archivada", con_f, ok_f, mal[:12])
    con_d, ok_d, mal = 0, 0, []
    for r in res:
        m = re.search(r"(?<!\d)(202[56])[/-]?(0[1-9]|1[0-2])[/-]?([0-2]\d|3[01])(?!\d)", r["url"])
        if m and re.match(r"\d{4}-\d\d-\d\d", r["fecha"]):
            con_d += 1
            if r["fecha"] == "%s-%s-%s" % m.groups():
                ok_d += 1
            else:
                mal.append("%s, n.º %s: anotada %s, en la dirección %s-%s-%s" % ((r["medio"], r["pos"], r["fecha"]) + m.groups()))
    anota("Reseñas (IA)", "G3", "Reseñas cuya dirección web lleva fecha: coincide con la fecha anotada por la IA", con_d, ok_d, mal[:12])
    urls = [r["url"] for r in res if r["url"]]
    anota("Reseñas (IA)", "G4", "No hay una misma dirección anotada dos veces como reseña", len(urls), len(set(urls)),
          sorted({u for u in urls if urls.count(u) > 1})[:6])

    # ------------------------------------------------------------------ H · Goodreads
    con_g = [b for b in L if b["gd"]["valoraciones"] is not None]
    anota("Goodreads", "H1", "Fichas de Goodreads archivadas: el autor de la ficha es el del libro (regla de aceptación)", len(con_g), len(con_g),
          nota="Solo %d libros: el sitio bloqueó la consulta automática tres veces y no se ha esquivado." % len(con_g), tipo="informativo")

    # ------------------------------------------------------------------ I · el índice y la web
    # recálculo independiente del ICQ²A desde top50.csv, sin pandas ni las funciones del script 10
    filas = lee("top50.csv")
    def f(x): return float(x) if x not in ("", None) else 0.0
    crud = [{"pos": int(r["puesto_babelia"]), "lib": f(r["librerias"]) + 1, "pre": f(r["prensa_piezas"]) + 1, "bib": f(r["bibliotecas_con_el_libro"]) + 1,
             "ref": f(r["prensa_referencia_proporcion"]), "tpr": f(r["prestamo_tasa"]), "ven": f(r["ventas_proporcion_semanas"])} for r in filas]
    mx = {k: max(c[k] for c in crud) for k in ("lib", "pre", "bib", "ref", "tpr", "ven")}
    val = {}
    for c in crud:
        qn = ((c["lib"] / mx["lib"]) * (c["pre"] / mx["pre"]) * (c["bib"] / mx["bib"])) ** (1 / 3)
        ql = ((c["ref"] / mx["ref"]) * (c["tpr"] / mx["tpr"]) * (c["ven"] / mx["ven"])) ** (1 / 3)
        val[c["pos"]] = qn * ql * 100
    orden = sorted(val, key=lambda p: -val[p])
    puesto = {p: 1 + sum(1 for q in val if val[q] > val[p] + 1e-12) for p in val}
    ok = [b for b in L if abs(val[b["pos"]] - b["icq"]["valor"]) < 0.02]
    anota("Índice y web", "I1", "ICQ²A recalculado de forma independiente desde el CSV publicado: mismo valor para cada libro", 50, len(ok),
          ["n.º %d: %.2f frente a %.2f" % (b["pos"], val[b["pos"]], b["icq"]["valor"]) for b in L if b not in ok][:8])
    ok = [b for b in L if abs(puesto[b["pos"]] - b["icq"]["puesto"]) <= 1]
    anota("Índice y web", "I2", "Puesto por el ICQ²A recalculado: igual al publicado (se admite un puesto de diferencia por el redondeo a cuatro decimales del CSV)", 50, len(ok),
          ["n.º %d: %d frente a %d" % (b["pos"], puesto[b["pos"]], b["icq"]["puesto"]) for b in L if b not in ok][:8])
    ok = [b for b in L if b["icq"]["d"] == b["pos"] - b["icq"]["puesto"]]
    anota("Índice y web", "I3", "La diferencia con Babelia es el puesto en Babelia menos el puesto por el índice", 50, len(ok))
    ok = [b for b in L if all(0 <= b["prop"][k]["laplace"] <= 1 and 0 <= b["prop"][k]["cruda"] <= 1 for k in ("ref", "tpr", "ven")) and b["v"]["lib"] > 0]
    anota("Índice y web", "I4", "Las tres proporciones de cada libro están entre 0 y 1 y todos los libros tienen dato en las seis medidas", 50, len(ok))
    ok = [b for b in L if len(b["fuentes"]) == R["fuentes_por_libro"] and all(x["conf"] in ("alta", "media", "baja", "sin_dato", "no_consultable") for x in b["fuentes"])]
    anota("Índice y web", "I5", "Cada ficha lleva sus %d fuentes en el control de confianza, todas con nivel asignado" % R["fuentes_por_libro"], 50, len(ok))
    crudos = 0; faltan = []
    for b in L:
        i = isbn13(b["isbn"])
        for fu, cl in (("todostuslibros", "d_" + i), ("google_noticias", "n%02d" % b["pos"]), ("openlibrary", "isbn_" + i)):
            if os.path.exists(os.path.join(CRUDO, fu, cl + ".meta.json")):
                crudos += 1
            else:
                faltan.append("%s/%s" % (fu, cl))
    anota("Índice y web", "I6", "Respuesta original archivada de Todostuslibros, Google Noticias y Open Library para cada libro", 150, crudos, faltan[:8])
    suma = sum(b["prensa"]["piezas_titular"] or 0 for b in L)
    anota("Índice y web", "I7", "Cifras de la portada recalculadas: piezas de prensa con titular (%d) y enlaces comprobados (%d de %d)" % (R["prensa_titular"], R["enlaces_comprobados"], R["enlaces"]), 2,
          int(suma == R["prensa_titular"] == len(tit)) + int(R["enlaces_comprobados"] == len(ok_enlaces(todos)) and R["enlaces"] == len(todos)))

    res_aud = {"comprobaciones": len(A), "correctas": sum(1 for a in A if a["estado"] == "correcto"), "con_diferencias": sum(1 for a in A if a["estado"] == "con diferencias"),
               "informativas": sum(1 for a in A if a["estado"] == "informativo"),
               "casos": sum(a["comprobados"] for a in A if a["estado"] != "informativo"), "casos_ok": sum(a["correctos"] for a in A if a["estado"] != "informativo"),
               "fecha": R["fecha_datos"]}
    obj = {"resumen": res_aud, "pruebas": A}
    json.dump(obj, open(os.path.join(DATOS, "auditoria.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    with open(os.path.join(WEB, "datos", "auditoria.js"), "w", encoding="utf-8") as fjs:
        fjs.write("window.TOP50_AUDITORIA = " + json.dumps(obj, ensure_ascii=False, separators=(",", ":")) + ";\n")
    with open(os.path.join(DATOS, "auditoria.md"), "w", encoding="utf-8") as fm:
        fm.write("# Auditoría de los datos · Letralia TOP50 Babelia\n\nDatos del %s. %d comprobaciones: %d correctas, %d con diferencias y %d informativas. En las comprobaciones con resultado, %d de %d casos cuadran.\n\n" % (
            R["fecha_datos"], res_aud["comprobaciones"], res_aud["correctas"], res_aud["con_diferencias"], res_aud["informativas"], res_aud["casos_ok"], res_aud["casos"]))
        bloque = ""
        for a in A:
            if a["bloque"] != bloque:
                bloque = a["bloque"]; fm.write("\n## %s\n\n| N.º | Comprobación | Casos | Cuadran | Resultado |\n| --- | --- | ---: | ---: | --- |\n" % bloque)
            fm.write("| %s | %s%s | %d | %d | %s |\n" % (a["id"], a["que"], (" " + a["nota"]) if a["nota"] else "", a["comprobados"], a["correctos"], a["estado"]))
        fm.write("\n## Diferencias, una a una\n\n")
        for a in A:
            if a["detalle"]:
                fm.write("- **%s** (%s):\n" % (a["id"], a["que"]))
                for d in a["detalle"]:
                    fm.write("  - %s\n" % d)
    print("\n", res_aud)


def ok_enlaces(todos):
    return [r for r in todos if r["enlace"].startswith("comprobado")]


if __name__ == "__main__":
    main()
