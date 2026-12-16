# -*- coding: utf-8 -*-
"""06b · Wikipedia: vistas del artículo del autor en todas las lenguas (enero-noviembre de 2026).

Complementa a 06_wikipedia.py, que mide solo la Wikipedia en español. Para cada autor con entidad de Wikidata
se suman las vistas de usuarios de su artículo en cada edición lingüística.
Entrada: datos/06_wikipedia.csv · Salida: datos/06b_wikipedia_lenguas.csv
"""
import importlib.util, os, urllib.parse
from _comun import lee_csv, escribe_csv

spec = importlib.util.spec_from_file_location("w6", os.path.join(os.path.dirname(os.path.abspath(__file__)), "06_wikipedia.py"))
w6 = importlib.util.module_from_spec(spec); spec.loader.exec_module(w6)


def main():
    filas = []
    for r in lee_csv("06_wikipedia.csv"):
        f = {"pos": int(r["pos"]), "autor": r["autor"], "wa_qid": r["wa_qid"]}
        if r["wa_qid"]:
            e = w6.entidad(r["wa_qid"])
            ws = w6.wikis(e)
            tot, det, fallos = 0, [], 0
            for k, t in sorted(ws.items()):
                v, u = w6.vistas(k[:-4].replace("_", "-") + ".wikipedia", t)
                if v is None:
                    fallos += 1
                elif v:
                    tot += v; det.append((k[:-4], v))
            det.sort(key=lambda x: -x[1])
            f.update(wa_lenguas=len(ws), wa_lenguas_con_vistas=len(det), wa_vistas_total=tot if not fallos else "", wa_fallos=fallos,
                     wa_top_lenguas="|".join("%s:%d" % x for x in det[:6]))
        filas.append(f)
        print("%2d %-26s lenguas=%-3s total=%-9s %s" % (f["pos"], r["autor"][:26], f.get("wa_lenguas", ""), f.get("wa_vistas_total", ""), f.get("wa_top_lenguas", "")[:70]), flush=True)
    escribe_csv("06b_wikipedia_lenguas.csv", filas, ["pos", "autor", "wa_qid", "wa_lenguas", "wa_lenguas_con_vistas", "wa_vistas_total", "wa_fallos", "wa_top_lenguas"])


if __name__ == "__main__":
    main()
