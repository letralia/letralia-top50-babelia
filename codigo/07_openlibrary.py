# -*- coding: utf-8 -*-
"""07 · Open Library: ficha de la edición por ISBN, obra, ediciones enlazadas, valoraciones y estanterías.
Entrada: datos/01_ediciones.csv · Salida: datos/07_openlibrary.csv
"""
import json
from _comun import Sesion, UA_API, lee_csv, escribe_csv, isbn13

S = Sesion("openlibrary", pausa=0.6, ua=UA_API)


def api(clave, url):
    meta, t = S.pide(clave, url)
    try:
        return meta, json.loads(t)
    except Exception:
        return meta, {}


def main():
    eds = [e for e in lee_csv("01_ediciones.csv") if e["principal"] == "1"]
    filas = []
    for L in eds:
        pos, isbn = int(L["pos"]), isbn13(L["isbn"])
        f = {"pos": pos, "titulo": L["titulo"], "isbn": isbn, "ol_consulta_url": "https://openlibrary.org/isbn/%s.json" % isbn}
        meta, d = api("isbn_%s" % isbn, f["ol_consulta_url"])
        f.update(ol_fecha=meta["fecha"], ol_http=meta["http"])
        w = (d.get("works") or [{}])[0].get("key", "")
        if meta["http"] == 200 and w:
            wk = w.rsplit("/", 1)[1]
            f.update(ol_via="isbn", ol_edicion=d.get("key", "").rsplit("/", 1)[-1], ol_obra=wk, ol_url="https://openlibrary.org" + w,
                     ol_revision=d.get("revision", ""))
            m2, e = api("eds_%s" % wk, "https://openlibrary.org/works/%s/editions.json?limit=1" % wk)
            f["ol_ediciones"] = e.get("size", "")
            m3, r = api("rat_%s" % wk, "https://openlibrary.org/works/%s/ratings.json" % wk)
            f["ol_valoraciones"] = (r.get("summary") or {}).get("count", "")
            f["ol_media"] = round((r.get("summary") or {}).get("average") or 0, 2) or ""
            m4, b = api("est_%s" % wk, "https://openlibrary.org/works/%s/bookshelves.json" % wk)
            c = b.get("counts") or {}
            f.update(ol_quiero_leer=c.get("want_to_read", ""), ol_leyendo=c.get("currently_reading", ""), ol_leido=c.get("already_read", ""))
        else:
            f["ol_via"] = "no_encontrado" if meta["http"] in (200, 404) else "error"
        filas.append(f)
        print("%2d %-40s %-13s obra=%-12s eds=%-3s val=%-3s quiero=%-3s" % (pos, L["titulo"][:40], f["ol_via"], f.get("ol_obra", ""),
              f.get("ol_ediciones", ""), f.get("ol_valoraciones", ""), f.get("ol_quiero_leer", "")))
    campos = ["pos", "titulo", "isbn", "ol_via", "ol_edicion", "ol_obra", "ol_url", "ol_revision", "ol_ediciones", "ol_valoraciones", "ol_media",
              "ol_quiero_leer", "ol_leyendo", "ol_leido", "ol_consulta_url", "ol_fecha", "ol_http"]
    escribe_csv("07_openlibrary.csv", filas, campos)
    print("\ncon ficha en Open Library:", sum(1 for f in filas if f["ol_via"] == "isbn"), "de", len(filas))


if __name__ == "__main__":
    main()
