# -*- coding: utf-8 -*-
"""08 · Reseñas, listas y premios localizados con búsqueda web asistida, y comprobación de cada enlace.

Los ficheros datos/resenas/lote_NN.json proceden de una búsqueda web asistida por IA (13-12-2026), con un tope de
consultas del buscador que se agotó: la cobertura es parcial y desigual entre libros. Aquí se reúnen y se comprueba
cada enlace con una petición directa: si la página responde y su texto nombra el título o al autor, el enlace queda
«comprobado»; si responde pero no se encuentra la mención, «sin mención»; si no deja leer, «no comprobable».
Salida: datos/08_resenas.csv, datos/08_listas.csv, datos/08_premios.csv
"""
import glob, hashlib, json, os, re
from _comun import DATOS, Sesion, lee_csv, escribe_csv, norm, texto_plano

S = Sesion("enlaces_resenas", pausa=0.4)


def comprueba(url, L):
    if not url.startswith("http"):
        return "sin_enlace", "", ""
    clave = hashlib.md5(url.encode("utf-8")).hexdigest()[:16]
    meta, h = S.pide(clave, url, reintentos=0)
    if meta["http"] != 200 or len(h) < 1500:
        return "no_comprobable", meta["http"], meta["fecha"]
    t = norm(texto_plano(h))
    tn = norm(L["titulo"].split(":")[0].split(". ")[0])
    ap = [w for w in norm(L["autor"]).split() if len(w) >= 4][-1:] or norm(L["autor"]).split()[-1:]
    orig = [norm(x) for x in L.get("_orig", [])]
    if tn in t or any(o and o in t for o in orig):
        return "comprobado_titulo", 200, meta["fecha"]
    if ap[0] in t.split():
        return "comprobado_autor", 200, meta["fecha"]
    return "sin_mencion", 200, meta["fecha"]


def main():
    lista = {int(L["pos"]): L for L in lee_csv("00_lista_babelia.csv")}
    for r in lee_csv("06_titulos_originales.csv"):
        lista[int(r["pos"])]["_orig"] = [t.strip() for t in r["titulos_originales"].split("|")]
    res, lis, pre, bus = [], [], [], []
    for p in sorted(glob.glob(os.path.join(DATOS, "resenas", "lote_*.json"))):
        d = json.load(open(p, encoding="utf-8"))
        for b in d["libros"]:
            pos = int(b["pos"]); L = lista[pos]
            bus.append({"pos": pos, "n_busquedas": len([q for q in b.get("busquedas", []) if "NO EJECUTADA" not in q.upper()]),
                        "observaciones": b.get("observaciones", "")})
            for r in b.get("resenas", []):
                est, http, fecha = comprueba(r.get("url", ""), L)
                res.append({"pos": pos, **{k: r.get(k, "") for k in ("medio", "tipo_medio", "tipo", "autor_resena", "fecha", "titular", "url",
                            "ambito", "valoracion", "verificacion", "nota")}, "enlace": est, "enlace_http": http, "enlace_fecha": fecha})
            for r in b.get("listas", []):
                est, http, fecha = comprueba(r.get("url", ""), L)
                lis.append({"pos": pos, **{k: r.get(k, "") for k in ("lista", "medio", "puesto", "fecha", "url", "ambito", "verificacion")},
                            "enlace": est, "enlace_http": http, "enlace_fecha": fecha})
            for r in b.get("premios", []):
                est, http, fecha = comprueba(r.get("url", ""), L)
                pre.append({"pos": pos, **{k: r.get(k, "") for k in ("premio", "anio", "resultado", "url", "verificacion")},
                            "enlace": est, "enlace_http": http, "enlace_fecha": fecha})
    escribe_csv("08_resenas.csv", res); escribe_csv("08_listas.csv", lis); escribe_csv("08_premios.csv", pre); escribe_csv("08_busquedas.csv", bus)
    import collections
    print("reseñas", len(res), dict(collections.Counter(r["enlace"] for r in res)))
    print("listas", len(lis), dict(collections.Counter(r["enlace"] for r in lis)))
    print("premios", len(pre), dict(collections.Counter(r["enlace"] for r in pre)))


if __name__ == "__main__":
    main()
