# -*- coding: utf-8 -*-
"""01d · «Los libros más vendidos» de El Cultural (El Español): listas semanales de ficción y no ficción.

Cada lista semanal da puesto, título, autor, editorial, puesto de la semana anterior y semanas en lista. Se recogen
todas las semanas publicadas desde el 1 de enero de 2026 hasta la fecha de consulta y se buscan en ellas los 50
libros por título y autor (los dos deben coincidir: hay títulos repetidos, como «El viaje»).
Salida: datos/01d_vendidos_cultural_semanas.csv (una fila por libro y semana), datos/01d_vendidos_cultural.csv (resumen)
"""
import re
from _comun import Sesion, lee_csv, escribe_csv, norm, texto_plano

S = Sesion("elcultural_vendidos", pausa=1.2)
BASE = "https://www.elespanol.com/el-cultural/letras/los-libros-mas-vendidos/"
DESDE = "20260101"
# dos formatos a lo largo del año: «AUTOR|Editorial / Semana anterior…» y «Autor | / Editorial / Semana anterior…»
ENTRADA = re.compile(r"(\d{1,2})\. \| ([^|]+?) \| ([^|]+?) ?\| ?/? ?([^/|]+?) / Semana anterior: ([^/|]+?) / Semanas en lista: (\d+)")
CATS = ["ficción", "no ficción", "poesía", "infantil y juvenil", "bolsillo", "cómic", "otros"]


def main():
    urls = {}
    for i, u in enumerate([BASE, BASE + "2/"]):
        m, h = S.pide("indice_%d" % (i + 1), u, cache=(i > 0))   # la primera página cambia cada semana: no se toma de la caché
        for x in re.findall(r'href="((?:https://www\.elespanol\.com)?/el-cultural/letras/los-libros-mas-vendidos/(\d{8})/[^"]+\.html)"', h):
            urls.setdefault(x[1], x[0] if x[0].startswith("http") else "https://www.elespanol.com" + x[0])
    semanas = sorted(k for k in urls if k >= DESDE)
    lista = lee_csv("00_lista_babelia.csv")
    claves = []
    for L in lista:
        ap = [w for w in norm(L["autor"]).split() if len(w) >= 3]
        claves.append((int(L["pos"]), norm(L["titulo"].split(":")[0].split(". ")[0]), ap, L))
    filas, tam = [], {}
    for sem in semanas:
        m, h = S.pide("semana_%s" % sem, urls[sem])
        t = texto_plano(h)
        corte = None
        ents = list(ENTRADA.finditer(t))
        # categoría de cada entrada: el último rótulo de sección (Ficción, No ficción, Poesía…) que precede a un «1.»
        rotulos = []
        for r1 in re.finditer(r"\| 1\. \|", t):
            previos = [x.strip().lower() for x in t[max(0, r1.start() - 260):r1.start()].split(" | ")]
            cats = [x for x in previos[-5:] if x in CATS]
            if cats:
                rotulos.append((r1.start(), cats[-1]))
        n_cat = {}
        for e in ents:
            p = int(e.group(1))
            antes = [c for x, c in rotulos if x < e.start()]
            cat = antes[-1] if antes else "sin rótulo"
            n_cat[cat] = n_cat.get(cat, 0) + 1
            tit, aut = norm(e.group(2)), norm(e.group(3)).split()
            for pos, tn, ap, L in claves:
                if (tit == tn or tit.startswith(tn + " ") or tn.startswith(tit + " ")) and sum(1 for w in ap if w in aut) >= min(2, len(ap)):
                    filas.append({"pos": pos, "titulo": L["titulo"], "semana": "%s-%s-%s" % (sem[:4], sem[4:6], sem[6:]), "categoria": cat, "puesto": p,
                                  "semana_anterior": e.group(5).strip(), "semanas_en_lista": int(e.group(6)), "titulo_lista": e.group(2).strip(),
                                  "autor_lista": e.group(3).strip(), "editorial_lista": e.group(4).strip(), "url": urls[sem], "fecha_consulta": m["fecha"]})
        tam[sem] = n_cat
        print(sem, "entradas", len(ents), n_cat, "· de los 50:", sum(1 for f in filas if f["semana"].replace("-", "") == sem), flush=True)
    escribe_csv("01d_vendidos_cultural_semanas.csv", filas or [{}])
    res = []
    for pos, tn, ap, L in claves:
        mias = [f for f in filas if f["pos"] == pos]
        r = {"pos": pos, "titulo": L["titulo"], "ec_listas_consultadas": len(semanas), "ec_desde": semanas[0] if semanas else "", "ec_hasta": semanas[-1] if semanas else "",
             "ec_consulta_url": BASE}
        if mias:
            # la medida es el recuento propio: semanas de 2026 en las que el libro está en alguna lista archivada.
            # El contador que publica la lista se guarda aparte: a veces retrocede de una semana a otra.
            r.update(ec_semanas=len({f["semana"] for f in mias}), ec_contador=max(f["semanas_en_lista"] for f in mias),
                     ec_mejor_puesto=min(f["puesto"] for f in mias), ec_categoria=mias[0]["categoria"], ec_primera=min(f["semana"] for f in mias),
                     ec_ultima=max(f["semana"] for f in mias), ec_url=max(mias, key=lambda f: f["semana"])["url"])
        else:
            r.update(ec_semanas=0, ec_contador=0)
        res.append(r)
    escribe_csv("01d_vendidos_cultural.csv", res, ["pos", "titulo", "ec_semanas", "ec_contador", "ec_mejor_puesto", "ec_categoria", "ec_primera", "ec_ultima",
                                                    "ec_url", "ec_listas_consultadas", "ec_desde", "ec_hasta", "ec_consulta_url"])
    print("\nsemanas consultadas:", len(semanas), semanas[0], "a", semanas[-1], "· semanas sin entradas leídas:", [k for k, v in tam.items() if not v])
    print("tamaños de lista vistos:", sorted({str(v) for v in tam.values()})[:6])
    for r in res:
        if r["ec_semanas"]:
            print("  n.º %-2d %-40s semanas=%-2d contador=%-2d mejor puesto=%-2d %s (%s a %s)" % (r["pos"], r["titulo"][:40], r["ec_semanas"], r["ec_contador"], r["ec_mejor_puesto"], r["ec_categoria"], r["ec_primera"], r["ec_ultima"]))


if __name__ == "__main__":
    main()
