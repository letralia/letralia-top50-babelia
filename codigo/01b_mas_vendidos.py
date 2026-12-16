# -*- coding: utf-8 -*-
"""01b · Los 100 más vendidos en librerías (Todostuslibros, CEGAL): lista semanal general y lista de libros de fondo.

Se guarda cada lista tal como se publica el día de la consulta y se busca en ellas cada ISBN de las ediciones
identificadas. La semana de la lista es anterior a la publicación de la lista de Babelia.
Entrada: datos/01_ediciones.csv · Salida: datos/01b_mas_vendidos.csv (una fila por libro y lista en la que aparece),
datos/01b_listas_vendidos.csv (las listas consultadas)
"""
import html, re
from _comun import Sesion, lee_csv, escribe_csv, isbn13, texto_plano

S = Sesion("todostuslibros_vendidos", pausa=1.5)
BASE = "https://www.todostuslibros.com/mas_vendidos"


def bloques(h):
    out = []
    for b in re.findall(r'(?s)<li\s+class="book-col"(.*?)</li>', h):
        g = lambda k: html.unescape((re.search(r'data-gtm-%s="([^"]*)"' % k, b) or [0, ""])[1])
        out.append({"puesto": int(g("index") or 0), "isbn": isbn13(g("isbn")), "titulo": g("titulo")})
    return out


def main():
    meta, h = S.pide("general", BASE)
    semana = (re.search(r"\(Del (\d\d/\d\d/\d{4}) al (\d\d/\d\d/\d{4})\)", texto_plano(h)) or [0, "", ""])
    cats = []
    for m in re.finditer(r'(?s)<input[^>]*id="categoria-(\d+)"[^>]*>.*?<label[^>]*>(.*?)</label>', h):
        nombre = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", m.group(2)))).strip()
        nombre = re.sub(r"\s*\(?\d+\)?$", "", nombre)
        if (m.group(1), nombre) not in cats:
            cats.append((m.group(1), nombre))
    listas = [("general", "Top semanal, todas las categorías", BASE)]
    # las listas por categoría no se usan: el formulario no deja asociar con seguridad cada código a su nombre
    listas += [("fondo", "Top de libros de fondo", BASE + "?longsellers=true")]
    eds = lee_csv("01_ediciones.csv")
    mios = {isbn13(e["isbn"]): e for e in eds if e.get("isbn")}
    filas, res = [], []
    for clave, nombre, url in listas:
        meta, h = S.pide(clave, url)
        bl = bloques(h)
        res.append({"lista": clave, "nombre": nombre, "url": url, "libros": len(bl), "semana_desde": semana[1], "semana_hasta": semana[2],
                    "fecha": meta["fecha"], "http": meta["http"]})
        for b in bl:
            if b["isbn"] in mios:
                e = mios[b["isbn"]]
                filas.append({"pos": int(e["pos"]), "titulo": e["titulo"], "isbn": b["isbn"], "principal": e["principal"], "lista": clave, "lista_nombre": nombre,
                              "puesto": b["puesto"], "de": len(bl), "url": url, "fecha": meta["fecha"]})
        print("%-10s %-55s libros=%-3d de los 50: %d" % (clave, nombre[:55], len(bl), sum(1 for f in filas if f["lista"] == clave)))
    filas.sort(key=lambda f: (f["pos"], f["lista"] != "general", f["puesto"]))
    escribe_csv("01b_mas_vendidos.csv", filas or [{"pos": "", "titulo": "", "isbn": "", "principal": "", "lista": "", "lista_nombre": "", "puesto": "", "de": "", "url": "", "fecha": ""}])
    escribe_csv("01b_listas_vendidos.csv", res)
    print("semana:", semana[1], "a", semana[2])
    for f in filas:
        if f["lista"] in ("general", "fondo"):
            print("  n.º Babelia %-2s %-40s %s puesto %d" % (f["pos"], f["titulo"][:40], f["lista"], f["puesto"]))


if __name__ == "__main__":
    main()
