# -*- coding: utf-8 -*-
"""02 · Goodreads (GD): valoraciones, media, reparto de estrellas y reseñas escritas, por obra.

Goodreads agrupa todas las ediciones y lenguas de una obra: las cifras son de la obra entera (igual que en el
corpus LETRAL-IA), no de la edición española. Por eso se guarda también cuántas reseñas escritas están en español.

El 13-12-2026 el sitio respondió tres veces con un control anti-bots (HTTP 202, x-amzn-waf-action: challenge): a las
13:33, ante una tanda rápida; a las 14:36, tras dieciséis peticiones a una cada 20 segundos, y a las 15:08, a la
tercera petición. Ese control no se esquiva. Por eso el script, por defecto, NO llama a Goodreads y solo lee lo
archivado en crudo/goodreads/ (7 libros);
con --consultar intenta consultas nuevas, a una cada 20 segundos y en orden aleatorio (semilla fija), y deja de pedir
en cuanto aparece el bloqueo.

Si existe datos/entrada_goodreads.csv (formato de «FC10. goodreads_datos.csv»), sus cifras tienen prioridad.
Entrada: datos/01_ediciones.csv · Salida: datos/02_goodreads.csv, datos/02_goodreads_detalle.json
"""
import csv, json, os, random, re, sys, urllib.parse
from datetime import datetime, timezone
from _comun import DATOS, Sesion, lee_csv, escribe_csv, escribe_json, norm, isbn13

PAUSA = 20.0
S = Sesion("goodreads", pausa=PAUSA)
NEXT = re.compile(r'(?s)<script id="__NEXT_DATA__" type="application/json">(.*?)</script>')
ENTRADA = os.path.join(DATOS, "entrada_goodreads.csv")


class Bloqueo(Exception):
    pass


class SinCache(Exception):
    pass


# Por defecto el script NO llama a Goodreads: solo lee lo ya archivado en crudo/goodreads/.
# Para intentar una consulta nueva hay que pedirlo con --consultar (y se detiene al primer bloqueo).
CONSULTAR = "--consultar" in sys.argv
ESTADO = {"bloqueo": ""}


def pide(clave, url):
    c = S.en_cache(clave)
    if c and c[0].get("http") == 200 and len(c[1]) > 5000:
        return c
    if not CONSULTAR or ESTADO["bloqueo"]:
        raise SinCache(clave)
    meta, h = S.pide(clave, url, cache=False, reintentos=0, guarda=False)
    if meta.get("http") != 200 or len(h) < 5000:
        ESTADO["bloqueo"] = "HTTP %s, %d bytes en %s" % (meta.get("http"), len(h), url)
        raise Bloqueo(ESTADO["bloqueo"])
    r = S._ruta(clave)
    with open(r + ".meta.json", "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)
    with open(r + ".txt", "w", encoding="utf-8") as f:
        f.write(h)
    return meta, h


def ficha(h):
    m = NEXT.search(h)
    if not m:
        return None
    try:
        ap = json.loads(m.group(1))["props"]["pageProps"]["apolloState"]
    except Exception:
        return None
    obra = next((v for k, v in ap.items() if k.startswith("Work:") and v.get("stats")), None)
    if not obra:
        return None
    libro = None
    for k, v in (ap.get("ROOT_QUERY") or {}).items():
        if k.startswith("getBookByLegacyId") and isinstance(v, dict) and "__ref" in v:
            libro = ap.get(v["__ref"])
    if not libro:
        libro = next((v for k, v in ap.items() if k.startswith("Book:") and v.get("details")), None)
    autores = [v.get("name", "") for k, v in ap.items() if k.startswith("Contributor:") and v.get("name")]
    st, det = obra["stats"], obra.get("details") or {}
    bd = (libro or {}).get("details") or {}
    ms = lambda t: datetime.fromtimestamp(t / 1000, timezone.utc).date().isoformat() if t else ""
    return {
        "gd_libro_id": (libro or {}).get("legacyId", ""), "gd_url": (libro or {}).get("webUrl", ""),
        "gd_titulo": (libro or {}).get("title", ""), "gd_isbn13": bd.get("isbn13") or "",
        "gd_editorial": bd.get("publisher") or "", "gd_lengua": (bd.get("language") or {}).get("name", ""),
        "gd_obra_id": obra.get("legacyId", ""), "gd_obra_url": det.get("webUrl", ""),
        "gd_titulo_original": (det.get("originalTitle") or "").strip(), "gd_primera_publicacion": ms(det.get("publicationTime")),
        "gd_valoraciones": st.get("ratingsCount"), "gd_media": st.get("averageRating"), "gd_resenas": st.get("textReviewsCount"),
        "gd_estrellas": "|".join(str(x) for x in (st.get("ratingsCountDist") or [])),
        "gd_resenas_es": next((x["count"] for x in st.get("textReviewsLanguageCounts") or [] if x.get("isoLanguageCode") == "es"), 0),
        "_resenas_lengua": {x["isoLanguageCode"]: x["count"] for x in st.get("textReviewsLanguageCounts") or []},
        "_premios": [{"premio": a.get("name"), "resultado": a.get("designation"), "anio": ms(a.get("awardedAt"))[:4]} for a in det.get("awardsWon") or []],
        "_autores": autores,
    }


def autor_ok(f, L):
    apell = [w for w in norm(L["autor"]).split() if len(w) >= 3]
    au = " ".join(norm(a) for a in f["_autores"]).split()
    return sum(1 for w in apell if w in au) >= min(2, len(apell))


def consulta(L, isbns):
    """(fila, detalle) de un libro. Lanza Bloqueo si el sitio corta."""
    pos = int(L["pos"])
    for isbn in isbns:   # 1) por ISBN: Goodreads redirige a la ficha si conoce la edición
        meta, h = pide("isbn_%s" % isbn, "https://www.goodreads.com/search?q=" + isbn)
        f = ficha(h)
        if f and autor_ok(f, L):
            return f, "isbn" if f["gd_isbn13"] == isbn else "isbn_redirigido", meta
    # 2) por título y autor: primer resultado cuyo autor y título coinciden
    q = L["titulo"].split(":")[0] + " " + L["autor"]
    meta, hb = pide("busca_%02d" % pos, "https://www.goodreads.com/search?q=" + urllib.parse.quote_plus(q))
    ids = []
    for m in re.finditer(r'href="/book/show/(\d+)[^"]*"', hb):
        if m.group(1) not in ids:
            ids.append(m.group(1))
    tn = norm(L["titulo"].split(":")[0])
    for bid in ids[:3]:
        meta, h = pide("libro_%s" % bid, "https://www.goodreads.com/book/show/" + bid)
        f = ficha(h)
        if f and autor_ok(f, L) and (norm(f["gd_titulo"]).startswith(tn) or tn.startswith(norm(f["gd_titulo"]))):
            return f, "titulo_autor", meta
    return None, "no_encontrado", meta


def main():
    eds = lee_csv("01_ediciones.csv")
    por_pos = {}
    for e in eds:
        por_pos.setdefault(int(e["pos"]), []).append(e)
    orden = sorted(por_pos)
    random.Random(20261213).shuffle(orden)
    res, bloqueo = {}, ""
    for i, pos in enumerate(orden):
        L = next(e for e in por_pos[pos] if e["principal"] == "1")
        isbns = [isbn13(L["isbn"])]
        try:
            f, via, meta = consulta(L, isbns)
        except Bloqueo as e:
            bloqueo = str(e)
            print("BLOQUEO en el libro %d (%d de %d): %s" % (pos, i + 1, len(orden), bloqueo), flush=True)
            continue
        except SinCache:
            continue
        res[pos] = (f, via, meta)
        print("%2d/%d  n.º %-2d %-36s %-15s val=%-7s media=%-5s res=%-5s es=%s" % (
            i + 1, len(orden), pos, L["titulo"][:36], via, f["gd_valoraciones"] if f else "", f["gd_media"] if f else "",
            f["gd_resenas"] if f else "", f["gd_resenas_es"] if f else ""), flush=True)
    aport = {}
    if os.path.exists(ENTRADA):
        with open(ENTRADA, encoding="utf-8-sig", newline="") as fh:
            for r in csv.DictReader(fh, delimiter=";"):
                aport[isbn13(r.get("isbn13", ""))] = r
    filas, detalle = [], {}
    for pos in sorted(por_pos):
        L = next(e for e in por_pos[pos] if e["principal"] == "1")
        isbn = isbn13(L["isbn"])
        fila = {"pos": pos, "titulo": L["titulo"], "isbn": isbn, "gd_consulta_url": "https://www.goodreads.com/search?q=" + isbn}
        if pos in res:
            f, via, meta = res[pos]
            fila.update(gd_via=via, gd_fecha=meta["fecha"])
            if f:
                fila.update({k: v for k, v in f.items() if not k.startswith("_")})
                detalle[str(pos)] = {"resenas_lengua": f["_resenas_lengua"], "premios": f["_premios"], "autores": f["_autores"]}
        else:
            fila.update(gd_via="bloqueada", gd_fecha="")
        mejores = [aport[isbn13(e["isbn"])] for e in por_pos[pos] if isbn13(e.get("isbn", "")) in aport]
        if mejores:
            r = max(mejores, key=lambda r: int(float(r.get("ratings_count") or 0)))
            fila.update(gd_via="fichero_aportado", gd_url=r.get("url", ""), gd_valoraciones=int(float(r.get("ratings_count") or 0)),
                        gd_media=r.get("average_rating", ""), gd_resenas=r.get("reviews_count", ""),
                        gd_estrellas="|".join(str(r.get("ratings_%d" % i, "")) for i in range(1, 6)))
        filas.append(fila)
    campos = ["pos", "titulo", "isbn", "gd_via", "gd_libro_id", "gd_url", "gd_titulo", "gd_isbn13", "gd_editorial", "gd_lengua", "gd_obra_id",
              "gd_obra_url", "gd_titulo_original", "gd_primera_publicacion", "gd_valoraciones", "gd_media", "gd_resenas", "gd_resenas_es",
              "gd_estrellas", "gd_consulta_url", "gd_fecha"]
    escribe_csv("02_goodreads.csv", filas, campos)
    escribe_json("02_goodreads_detalle.json", detalle)
    import collections
    print("\nGD:", dict(collections.Counter(f["gd_via"] for f in filas)), "· bloqueo:", bloqueo or "no")


if __name__ == "__main__":
    main()
