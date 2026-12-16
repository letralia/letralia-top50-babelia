# -*- coding: utf-8 -*-
"""04 · REBIUN: centros (bibliotecas universitarias y de investigación) con algún ejemplar.

Consulta por ISBN en el catálogo colectivo (rebiun.baratz.es). Si el ISBN no da resultados, se busca por
título y autor y solo se acepta un registro único cuyo título coincide y lleva año 2025 o 2026.
Entrada: datos/01_ediciones.csv · Salida: datos/04_rebiun.csv
"""
import re
from _comun import Sesion, lee_csv, escribe_csv, norm, isbn13, texto_plano

B = "https://rebiun.baratz.es"
S = Sesion("rebiun", pausa=1.5)


def formulario():
    meta, h = S.pide("_home", B + "/OpacDiscovery/public/home", cache=False, guarda=False)
    form = re.search(r'(?s)<form[^>]*id="solrSearch".*?</form>', h).group(0)
    campos = {}
    for m in re.finditer(r"(?s)<input\b([^>]*)>", form):
        n = re.search(r'name="([^"]+)"', m.group(1)); v = re.search(r'value="([^"]*)"', m.group(1))
        if n:
            campos[n.group(1)] = v.group(1) if v else ""
    for m in re.finditer(r'(?s)<select\b[^>]*name="([^"]+)".*?</select>', form):
        sel = re.search(r'<option\s+value="([^"]*)"[^>]*selected', m.group(0))
        campos[m.group(1)] = sel.group(1) if sel else ""
    return campos


def lee(h):
    centros = sorted(set(re.findall(r"facetType=fcoleccion&amp;facet=([^&\"]+)", h)))
    locs = [int(x) for x in re.findall(r'(?s)Localizaciones:</span>\s*<th>\s*<span[^>]*>(\d+)</span>', h)]
    titulos = [re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", t)).strip()
               for t in re.findall(r'(?s)<h3[^>]*class="[^"]*item-title[^"]*"[^>]*>(.*?)</h3>', h)]
    det = re.findall(r'href="(/OpacDiscovery/public/catalog/detail/[A-Za-z0-9_=-]+)', h)
    return centros, locs, titulos, det


def main():
    eds = [e for e in lee_csv("01_ediciones.csv") if e["principal"] == "1"]
    filas = []
    for L in eds:
        pos, isbn = int(L["pos"]), isbn13(L["isbn"])
        via = "isbn"
        c = S.en_cache("isbn_%s" % isbn)
        if c and c[0].get("http") == 200:
            meta, h = c
        else:
            d = formulario(); d["solrSearch.query"] = isbn
            meta, h = S.pide("isbn_%s" % isbn, B + "/OpacDiscovery/public/search/action", datos=d, cache=False)
        centros, locs, titulos, det = lee(h)
        if not locs:
            via = "titulo_autor"
            ap = [w for w in norm(L["autor"]).split() if len(w) >= 4][-1:] or norm(L["autor"]).split()[-1:]
            q = '"%s" %s' % (L["titulo"].split(":")[0], ap[0])
            c = S.en_cache("ta_%02d" % pos)
            if c and c[0].get("http") == 200:
                meta, h = c
            else:
                d = formulario(); d["solrSearch.query"] = q
                meta, h = S.pide("ta_%02d" % pos, B + "/OpacDiscovery/public/search/action", datos=d, cache=False)
            centros, locs, titulos, det = lee(h)
            t = texto_plano(h)
            tn = norm(L["titulo"].split(":")[0])
            ok = len(locs) == 1 and tn in norm(t) and re.search(r"\b202[56]\b", t)
            if not ok:
                via = "no_encontrado" if not locs else "dudoso"
                if via == "dudoso":
                    centros, locs = [], []
        filas.append({"pos": pos, "titulo": L["titulo"], "isbn": isbn, "rb_via": via,
                      "rb_registros": len(locs) if locs else 0,
                      "rb_centros": len(centros) if centros else (0 if via == "no_encontrado" else ""),
                      "rb_localizaciones": sum(locs) if locs else 0, "rb_codigos": "|".join(centros),
                      "rb_url": (B + det[0]) if det and locs else "", "rb_consulta": meta.get("post", {}).get("solrSearch.query", ""),
                      "rb_consulta_url": B + "/OpacDiscovery/public/search/action", "rb_fecha": meta["fecha"], "rb_http": meta["http"]})
        f = filas[-1]
        print("%2d %-40s %-13s reg=%s centros=%-3s loc=%-3s" % (pos, L["titulo"][:40], via, f["rb_registros"], f["rb_centros"], f["rb_localizaciones"]))
    escribe_csv("04_rebiun.csv", filas)
    print("\ncon registro en REBIUN:", sum(1 for f in filas if f["rb_registros"]), "de", len(filas))


if __name__ == "__main__":
    main()
