# -*- coding: utf-8 -*-
"""01c · Registro oficial del ISBN (Base de datos de libros editados en España, Ministerio de Cultura).

Segunda fuente para la edición: sirve para auditar lo que da Todostuslibros (título, autor, editorial, año, lengua,
traducción). Los ISBN no españoles (prefijos distintos de 978-84 y 979-13) no están en este registro.
Entrada: datos/01_ediciones.csv · Salida: datos/01c_isbn_oficial.csv
"""
import html, re
from _comun import Sesion, lee_csv, escribe_csv, isbn13, texto_plano

B = "https://www.cultura.gob.es"
S = Sesion("isbn_oficial", pausa=1.2, codif="latin-1")


def formulario():
    m, h = S.pide("_form", B + "/webISBN/tituloSimpleFilter.do?cache=init&prev_layout=busquedaisbn&layout=busquedaisbn&language=es", cache=False, guarda=False)
    return re.search(r'<form id="libroBusquedaSimpleForm"[^>]*action="([^"]+)"', h).group(1)


def campo(t, etiqueta):
    m = re.search(re.escape(etiqueta) + r"\s*\|\s*([^|]+)", t)
    return m.group(1).strip() if m else ""


def main():
    eds = [e for e in lee_csv("01_ediciones.csv") if e["principal"] == "1"]
    filas = []
    acc = None
    for i, L in enumerate(eds):
        pos, isbn = int(L["pos"]), isbn13(L["isbn"])
        f = {"pos": pos, "titulo": L["titulo"], "isbn": isbn}
        if not (isbn.startswith("97884") or isbn.startswith("97913")):
            f.update(of_via="isbn_no_espanol")
            filas.append(f); print(pos, L["titulo"][:40], "ISBN no español"); continue
        c = S.en_cache("b_%s" % isbn)
        if c and c[0].get("http") == 200 and "Listado abreviado" in c[1] + "" or (c and "Detalle" in c[1]):
            meta, h = c
        else:
            if acc is None or i % 15 == 0:
                acc = formulario()
            d = {"params.forzaQuery": "N", "params.cdispo": "A", "params.cisbnExt": isbn, "params.liConceptosExt[0].texto": "", "action": "Buscar",
                 "language": "es", "prev_layout": "busquedaisbn", "layout": "busquedaisbn"}
            meta, h = S.pide("b_%s" % isbn, B + acc, datos=d, cache=False)
        t = texto_plano(h)
        f.update(of_fecha=meta["fecha"], of_http=meta["http"], of_consulta_url=B + "/webISBN/tituloSimpleFilter.do?cache=init&prev_layout=busquedaisbn&layout=busquedaisbn&language=es")
        if isbn not in {isbn13(x) for x in re.findall(r"97[89][-0-9]{10,16}", t)}:
            f.update(of_via="no_encontrado")
            filas.append(f); print(pos, L["titulo"][:40], "no encontrado"); continue
        m = re.search(r"Título:\s*\|\s*([^|]+)\|\s*\((\d{4})\)", t)
        f.update(of_via="isbn", of_titulo=m.group(1).strip() if m else campo(t, "Título:"), of_anio=m.group(2) if m else "",
                 of_autor=campo(t, "Autor/es:"), of_editorial=campo(t, "Editorial/es:"))
        det = re.search(r'href="(/webISBN/tituloDetalle\.do[^"]+)"', h)
        if det:
            m2, h2 = S.pide("d_%s" % isbn, B + html.unescape(det.group(1)))
            t2 = texto_plano(h2)
            f.update(of_lengua=campo(t2, "Lengua/s de publicación:") or campo(t2, "Lengua de publicación:"),
                     of_lengua_traduccion=campo(t2, "Lengua/s de traducción:") or campo(t2, "Lengua de traducción:"),
                     of_fecha_edicion=campo(t2, "Fecha de edición:") or campo(t2, "Fecha Edición:"), of_materia=campo(t2, "Materia/s:"),
                     of_precio=campo(t2, "Precio:"), of_coleccion=campo(t2, "Colección:"), of_url=B + html.unescape(det.group(1)).split("&action")[0])
        filas.append(f)
        print("%2d %-34s %-30s %-4s %-26s | %s | trad: %s | %s" % (pos, L["titulo"][:34], f["of_titulo"][:30], f["of_anio"], f["of_editorial"][:26], f.get("of_lengua", ""), f.get("of_lengua_traduccion", ""), f.get("of_fecha_edicion", "")), flush=True)
    campos = ["pos", "titulo", "isbn", "of_via", "of_titulo", "of_autor", "of_editorial", "of_anio", "of_fecha_edicion", "of_lengua", "of_lengua_traduccion",
              "of_materia", "of_coleccion", "of_precio", "of_url", "of_consulta_url", "of_fecha", "of_http"]
    escribe_csv("01c_isbn_oficial.csv", filas, campos)
    import collections
    print(dict(collections.Counter(f["of_via"] for f in filas)))


if __name__ == "__main__":
    main()
