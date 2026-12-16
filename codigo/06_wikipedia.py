# -*- coding: utf-8 -*-
"""06 · Wikipedia y Wikidata: artículo del autor y artículo de la obra.

Autor: artículo de es.wikipedia con su nombre exacto (o, si no lo hay, entidad de Wikidata con ese nombre y una
ocupación compatible); vistas de usuarios de enero a noviembre de 2026 en es.wikipedia y número de ediciones
lingüísticas con artículo. Obra: entidad de Wikidata cuyo autor (P50) es ese autor y cuyo nombre coincide con el
título español o con uno de los títulos originales anotados; vistas 2026 sumadas en todas sus lenguas.
Entrada: datos/00_lista_babelia.csv, datos/06_titulos_originales.csv · Salida: datos/06_wikipedia.csv
"""
import json, re, urllib.parse
from _comun import Sesion, UA_API, lee_csv, escribe_csv, norm

S = Sesion("wikimedia", pausa=1.1, ua=UA_API)
INI, FIN = "2026010100", "2026113000"
OCUP_OK = re.compile(r"escritor|novelista|poeta|ensayista|periodista|historiador|filosof|dibujante|historietista|guionista|"
                     r"director|cineasta|critic|profesor|traductor|catedratic|politic|artista|autor|ilustrador|comisari|"
                     r"conservador|filolog|biograf|humorista|investigador")


def api(clave, url):
    meta, t = S.pide(clave, url)
    try:
        return meta, json.loads(t)
    except Exception:
        return meta, {}


def vistas(wiki, titulo):
    """suma de vistas de usuarios (sin robots) de enero a noviembre de 2026"""
    u = "https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/%s/all-access/user/%s/monthly/%s/%s" % (
        wiki, urllib.parse.quote(titulo.replace(" ", "_"), safe=""), INI, FIN)
    meta, d = api("pv_%s_%s" % (wiki, re.sub(r"\W+", "_", titulo)[:60]), u)
    if meta["http"] == 404:
        return 0, u
    if "items" not in d:
        return None, u
    return sum(i["views"] for i in d["items"]), u


def entidad(qid):
    meta, d = api("wd_%s" % qid, "https://www.wikidata.org/w/api.php?action=wbgetentities&ids=%s&props=labels|descriptions|claims|sitelinks&languages=es|en|fr|ca|eu|hu|gl|it|de&format=json" % qid)
    return (d.get("entities") or {}).get(qid, {})


def valores(e, prop):
    out = []
    for c in (e.get("claims") or {}).get(prop, []):
        v = ((c.get("mainsnak") or {}).get("datavalue") or {}).get("value")
        if isinstance(v, dict) and "id" in v:
            out.append(v["id"])
        elif isinstance(v, dict) and "time" in v:
            out.append(v["time"][1:5])
    return out


def etiqueta(qid):
    e = entidad(qid)
    l = e.get("labels") or {}
    return (l.get("es") or l.get("en") or {}).get("value", qid)


def wikis(e):
    """sitelinks de Wikipedia (no Wikiquote, Commons…)"""
    return {k: v["title"] for k, v in (e.get("sitelinks") or {}).items()
            if k.endswith("wiki") and k not in ("commonswiki", "specieswiki", "metawiki", "sourceswiki", "wikidatawiki")
            and not k.endswith(("quotewiki",))}


def busca_autor(nombre):
    """(qid, vía) o (None, motivo)"""
    # 1) artículo de es.wikipedia con el nombre exacto
    meta, d = api("eswiki_%s" % norm(nombre).replace(" ", "_"), "https://es.wikipedia.org/w/api.php?action=query&redirects=1&prop=pageprops&ppprop=wikibase_item|disambiguation&format=json&titles=" + urllib.parse.quote(nombre))
    for p in ((d.get("query") or {}).get("pages") or {}).values():
        pp = p.get("pageprops") or {}
        if "wikibase_item" in pp and "disambiguation" not in pp:
            e = entidad(pp["wikibase_item"])
            ocup = " ".join(norm(etiqueta(q)) for q in valores(e, "P106"))
            if "Q5" in valores(e, "P31") and OCUP_OK.search(ocup):
                return pp["wikibase_item"], "eswiki_nombre_exacto"
    # 2) entidad de Wikidata con ese nombre, persona y con ocupación compatible; solo si es única
    meta, d = api("wds_%s" % norm(nombre).replace(" ", "_"), "https://www.wikidata.org/w/api.php?action=wbsearchentities&language=es&uselang=es&type=item&limit=8&format=json&search=" + urllib.parse.quote(nombre))
    buenos = []
    for r in d.get("search", []):
        if norm(r.get("label", "")) != norm(nombre):
            continue
        e = entidad(r["id"])
        ocup = " ".join(norm(etiqueta(q)) for q in valores(e, "P106"))
        if "Q5" in valores(e, "P31") and OCUP_OK.search(ocup):
            buenos.append(r["id"])
    if len(buenos) == 1:
        return buenos[0], "wikidata_nombre_y_ocupacion"
    return None, "ambiguo" if buenos else "sin_entidad"


def obras_de(qid):
    q = ('SELECT ?w ?wLabel ?fecha (COUNT(DISTINCT ?sl) AS ?n) WHERE { ?w wdt:P50 wd:%s . OPTIONAL { ?w wdt:P577 ?fecha } '
         'OPTIONAL { ?sl schema:about ?w } SERVICE wikibase:label { bd:serviceParam wikibase:language "es,en,fr,ca,eu,hu,de,it" } } '
         'GROUP BY ?w ?wLabel ?fecha' % qid)
    meta, d = api("sparql_%s" % qid, "https://query.wikidata.org/sparql?format=json&query=" + urllib.parse.quote(q))
    out = {}
    for b in (d.get("results") or {}).get("bindings", []):
        w = b["w"]["value"].rsplit("/", 1)[1]
        out.setdefault(w, {"qid": w, "label": b.get("wLabel", {}).get("value", ""), "fecha": b.get("fecha", {}).get("value", "")[:4]})
    return list(out.values())


def main():
    lista = lee_csv("00_lista_babelia.csv")
    orig = {int(r["pos"]): [t.strip() for t in r["titulos_originales"].split("|") if t.strip()] for r in lee_csv("06_titulos_originales.csv")}
    filas = []
    for L in lista:
        pos = int(L["pos"])
        f = {"pos": pos, "titulo": L["titulo"], "autor": L["autor"]}
        qid, via = busca_autor(L["autor"])
        f.update(wa_qid=qid or "", wa_via=via)
        if qid:
            e = entidad(qid)
            w = wikis(e)
            f["wa_idiomas"] = len(w)
            f["wa_nacimiento"] = (valores(e, "P569") or [""])[0]
            f["wa_genero"] = "; ".join(etiqueta(q) for q in valores(e, "P21"))
            f["wa_pais"] = "; ".join(etiqueta(q) for q in valores(e, "P27"))
            f["wa_ocupacion"] = "; ".join(etiqueta(q) for q in valores(e, "P106")[:5])
            f["wa_descripcion"] = ((e.get("descriptions") or {}).get("es") or {}).get("value", "")
            if "eswiki" in w:
                v, u = vistas("es.wikipedia", w["eswiki"])
                f.update(wa_es_titulo=w["eswiki"], wa_es_url="https://es.wikipedia.org/wiki/" + urllib.parse.quote(w["eswiki"].replace(" ", "_")),
                         wa_es_vistas=v if v is not None else "", wa_vistas_api=u)
            # obra
            cands = obras_de(qid)
            claves = {norm(L["titulo"].split(":")[0])} | {norm(t) for t in orig.get(pos, [])}
            buenas = [c for c in cands if norm(c["label"]) in claves]
            f["wo_candidatas_autor"] = len(cands)
            if len(buenas) == 1:
                o = entidad(buenas[0]["qid"])
                ow = wikis(o)
                tot, det, fallo = 0, [], False
                for k, t in sorted(ow.items()):
                    v, u = vistas(k[:-4].replace("_", "-") + ".wikipedia", t)
                    if v is None:
                        fallo = True
                    elif v:
                        tot += v; det.append("%s:%d" % (k[:-4], v))
                if fallo:
                    tot = ""
                f.update(wo_qid=buenas[0]["qid"], wo_via="wikidata_autor_y_titulo", wo_nombre=buenas[0]["label"], wo_idiomas=len(ow),
                         wo_vistas=tot if ow else "", wo_detalle="|".join(det),
                         wo_es_url=("https://es.wikipedia.org/wiki/" + urllib.parse.quote(ow["eswiki"].replace(" ", "_"))) if "eswiki" in ow else "",
                         wo_url_principal=next(("https://%s.wikipedia.org/wiki/%s" % (k[:-4], urllib.parse.quote(t.replace(" ", "_"))) for k, t in sorted(ow.items(), key=lambda kv: (kv[0] != "eswiki", kv[0] != "enwiki"))), ""))
            else:
                f.update(wo_qid="", wo_via="sin_entidad" if not buenas else "ambiguo")
        f["w_fecha"] = S.en_cache("wd_%s" % qid)[0]["fecha"] if qid and S.en_cache("wd_%s" % qid) else ""
        filas.append(f)
        print("%2d %-26s %-28s %-10s idi=%-3s es=%-7s | obra: %-10s %-24s idi=%-2s vistas=%s" % (
            pos, L["autor"][:26], via, qid or "", f.get("wa_idiomas", ""), f.get("wa_es_vistas", ""), f.get("wo_qid", ""),
            f.get("wo_nombre", "")[:24], f.get("wo_idiomas", ""), f.get("wo_vistas", "")))
    campos = ["pos", "titulo", "autor", "wa_qid", "wa_via", "wa_descripcion", "wa_ocupacion", "wa_nacimiento", "wa_genero", "wa_pais",
              "wa_idiomas", "wa_es_titulo", "wa_es_url", "wa_es_vistas", "wa_vistas_api", "wo_candidatas_autor", "wo_qid", "wo_via",
              "wo_nombre", "wo_idiomas", "wo_vistas", "wo_detalle", "wo_es_url", "wo_url_principal", "w_fecha"]
    escribe_csv("06_wikipedia.csv", filas, campos)
    print("\nautores con entidad:", sum(1 for f in filas if f["wa_qid"]), "· obras con entidad:", sum(1 for f in filas if f.get("wo_qid")))


if __name__ == "__main__":
    main()
