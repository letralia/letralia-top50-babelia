# -*- coding: utf-8 -*-
"""09 · Trayectoria del autor en Letralia TOP10 (ficción editada en España, 2001-2025).

Cruza cada autor de la lista con los perfiles de Letralia TOP10 (plataforma/datos/autores.csv, periodo global).
Enlace: mismo identificador de Wikidata si los dos lados lo tienen; si no, nombre exacto normalizado.
Entrada: datos/00_lista_babelia.csv, datos/06_wikipedia.csv · Salida: datos/09_top10.csv
"""
import csv, os
from _comun import RAIZ, lee_csv, escribe_csv, norm

AUTORES = os.path.join(os.path.dirname(RAIZ), "_letralia", "plataforma", "datos", "autores.csv")
WEB_TOP10 = "https://letralia.github.io/letralia-top10/es/autor.html?id="


def main():
    with open(AUTORES, encoding="utf-8-sig", newline="") as f:
        au = [r for r in csv.DictReader(f) if r["periodo"] == "global"]
    por_nombre, por_qid = {}, {}
    for r in au:
        n = r["nombre"]
        if "," in n:
            a, b = n.split(",", 1); n = b.strip() + " " + a.strip()
        por_nombre.setdefault(norm(n), []).append(r)
        q = r["wikidata_url"].rsplit("/", 1)[-1] if r["wikidata_url"] else ""
        if q:
            por_qid.setdefault(q, []).append(r)
    wiki = {int(r["pos"]): r for r in lee_csv("06_wikipedia.csv")} if os.path.exists(os.path.join(RAIZ, "datos", "06_wikipedia.csv")) else {}
    filas = []
    for L in lee_csv("00_lista_babelia.csv"):
        pos = int(L["pos"]); qid = (wiki.get(pos) or {}).get("wa_qid", "")
        r, via = None, "sin_perfil"
        if qid and len(por_qid.get(qid, [])) == 1:
            r, via = por_qid[qid][0], "wikidata"
        elif len(por_nombre.get(norm(L["autor"]), [])) == 1:
            r = por_nombre[norm(L["autor"])][0]
            q2 = r["wikidata_url"].rsplit("/", 1)[-1] if r["wikidata_url"] else ""
            via = "nombre_exacto" if not (qid and q2 and qid != q2) else "conflicto_wikidata"
            if via == "conflicto_wikidata":
                r = None
        f = {"pos": pos, "autor": L["autor"], "t10_via": via}
        if r:
            f.update(t10_id=r["persona_id"], t10_nombre=r["nombre"], t10_url=WEB_TOP10 + r["persona_id"],
                     t10_obras=r["n_obras"], t10_incluidas=r["n_obras_incluidas"], t10_top1=r["n_obras_top1"],
                     t10_gd_h=r["gd_h"], t10_cc_h=r["cc_h"], t10_rb_h=r["rb_h"], t10_wp_h=r["wp_h"],
                     t10_gd_valoraciones=r["gd_valoraciones"], t10_cc_prestamos=r["cc_prestamos"], t10_rb_centros=r["rb_centros"],
                     t10_anio_min=r["anio_min"], t10_anio_max=r["anio_max"])
        filas.append(f)
    campos = ["pos", "autor", "t10_via", "t10_id", "t10_nombre", "t10_url", "t10_obras", "t10_incluidas", "t10_top1", "t10_gd_h", "t10_cc_h",
              "t10_rb_h", "t10_wp_h", "t10_gd_valoraciones", "t10_cc_prestamos", "t10_rb_centros", "t10_anio_min", "t10_anio_max"]
    escribe_csv("09_top10.csv", filas, campos)
    import collections
    print("autores con perfil en TOP10:", sum(1 for f in filas if f.get("t10_id")), "de", len(filas), dict(collections.Counter(f["t10_via"] for f in filas)))


if __name__ == "__main__":
    main()
