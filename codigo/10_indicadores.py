# -*- coding: utf-8 -*-
"""10 · Reúne todas las fuentes, calcula los indicadores, el índice sintético ICQ²A y el control de confianza.

Reglas (las del Atlas cultumétrico, adaptadas a un conjunto de 50 libros):
  - Nunca se inventa un cero: un libro sin registro en una fuente queda sin dato y no entra en su ranking.
    Sí son ceros reales los que la fuente permite observar (cero semanas en las listas de ventas, cero piezas).
  - No hay normalización por tema y periodo (no existe conjunto de referencia para 2026): cada libro se compara
    solo con los otros 49. El puesto es el orden descendente entre los libros con dato (empates: mismo puesto).
  - Tramos: podio (1-3), diez primeros (4-10), mitad alta (11-25), mitad baja (26 en adelante).

Índice sintético ICQ²A (Índice Cultumétrico Cuantitativo-Cualitativo). Adapta a los libros el IFQ²A-index de
Torres-Salinas, Moreno-Torres, Delgado-López-Cózar y Herrera (2011, Scientometrics, 88(3), 771-786):
  1. Seis medidas no restrictivas (con dato para los 50 libros) e independientes de la lista de Babelia: tres
     cuantitativas, que dependen del volumen (librerías, piezas de prensa, bibliotecas con el libro), y tres
     cualitativas, que son proporciones y no dependen del volumen (proporción de la prensa en medios de referencia,
     tasa de préstamo, proporción de semanas en las listas de ventas).
  2. Cada medida se normaliza en [0, 1] dividiendo por el máximo de los 50, como en el artículo.
  3. QN = raíz cúbica del producto de las tres cuantitativas; QL = raíz cúbica del producto de las tres cualitativas.
  4. ICQ²A = QN × QL.
  Dos adaptaciones, porque en libros hay recuentos nulos y proporciones con muy pocos casos (en universidades no):
  a los recuentos se les suma 1 antes de normalizar y las proporciones se estiman con la regla de sucesión de
  Laplace, (k + 1) / (n + 2). Se calcula también la variante sin esas dos adaptaciones.

Salida: datos/top50.json, datos/top50.csv, web/datos/top50.js (+ copia de los CSV en web/datos/)
"""
import csv, glob, json, math, os, re, shutil
from datetime import date
import pandas as pd
from _comun import DATOS, WEB, lee_csv, escribe_csv, isbn13

FECHA_DATOS = "2026-12-13"
FECHA_LISTA = "2026-12-12"
VISPERA = "2026-12-11"
EDITORIALES = {"Editorial Anagrama S.A.U.": "Anagrama", "Tusquets Editores S.A.": "Tusquets", "ALFAGUARA": "Alfaguara", "LUMEN": "Lumen",
               "ASTIBERRI EDICIONES": "Astiberri", "Libros del Asteroide S.L.U.": "Libros del Asteroide", "CAJA NEGRA EDITORA": "Caja Negra",
               "Galaxia Gutenberg, S.L.": "Galaxia Gutenberg", "AdN Editorial Grupo Anaya": "AdN (Alianza de Novelas)", "Candaya SL": "Candaya",
               "LIBROS DEL KO, SLL": "Libros del K.O.", "Editorial Crítica": "Crítica", "RESERVOIR BOOKS": "Reservoir Books",
               "Ediciones Destino": "Destino", "Alianza Editorial": "Alianza", "Feltrinelli Editores": "Feltrinelli"}
MESES = ["2025-%02d" % m for m in range(9, 13)] + ["2026-%02d" % m for m in range(1, 13)]
REDES_ORDEN = ["BPAND", "BPARA", "BPAST", "BPCAN", "BPCLM", "BPCYL", "BPCMA", "BPGAL", "BPNAV"]
REDES_SIN_EJEMPLARES = {"BPCLM"}   # dice si hay registro, pero no deja leer los ejemplares
# las seis medidas del índice: clave, dimensión, nombre corto
MEDIDAS = [("lib", "QN", "Librerías"), ("pre", "QN", "Prensa"), ("bib", "QN", "Bibliotecas"),
           ("ref", "QL", "Prensa de referencia"), ("tpr", "QL", "Tasa de préstamo"), ("ven", "QL", "Semanas en ventas")]
QN_K, QL_K = ["lib", "pre", "bib"], ["ref", "tpr", "ven"]
UMBRAL_COINCIDE = 5


def mil(n):
    if n is None or n == "":
        return "—"
    return "{:,}".format(int(n)).replace(",", ".")


def num(x):
    try:
        return int(float(x))
    except Exception:
        return None


def por_pos(nombre, multi=False):
    out = {}
    if not os.path.exists(os.path.join(DATOS, nombre)):
        return out
    for r in lee_csv(nombre):
        if not r.get("pos"):
            continue
        if multi:
            out.setdefault(int(r["pos"]), []).append(r)
        else:
            out[int(r["pos"])] = r
    return out


def kendall(x, y):
    """tau-b de Kendall, sin dependencias"""
    n = len(x); c = d = tx = ty = 0
    for i in range(n):
        for j in range(i + 1, n):
            a = (x[i] > x[j]) - (x[i] < x[j]); b = (y[i] > y[j]) - (y[i] < y[j])
            if a == 0 and b == 0:
                continue
            if a == 0:
                tx += 1
            elif b == 0:
                ty += 1
            elif a == b:
                c += 1
            else:
                d += 1
    den = math.sqrt((c + d + tx) * (c + d + ty))
    return (c - d) / den if den else 0.0


def geo(vals):
    p = 1.0
    for v in vals:
        p *= v
    return p ** (1.0 / len(vals))


def indice(libros, crudo, qn_k=QN_K, ql_k=QL_K, media="geo"):
    """ICQ²A a partir de un diccionario pos -> {medida: valor sin normalizar}. Devuelve pos -> (QN, QL, índice, normalizadas)."""
    mx = {k: max(crudo[b["pos"]][k] for b in libros) for k in qn_k + ql_k}
    out = {}
    for b in libros:
        n = {k: (crudo[b["pos"]][k] / mx[k] if mx[k] else 0.0) for k in qn_k + ql_k}
        f = geo if media == "geo" else (lambda v: sum(v) / len(v))
        qn, ql = f([n[k] for k in qn_k]), f([n[k] for k in ql_k])
        out[b["pos"]] = (qn, ql, qn * ql, n)
    return out


def puestos(valores):
    """pos -> puesto (1 = mayor valor; empates comparten puesto)"""
    s = pd.Series(valores, dtype="float")
    return {int(k): int(v) for k, v in s.rank(ascending=False, method="min").items()}


def main():
    lista = lee_csv("00_lista_babelia.csv")
    eds = por_pos("01_ediciones.csv", multi=True)
    of, ec, top100 = por_pos("01c_isbn_oficial.csv"), por_pos("01d_vendidos_cultural.csv"), por_pos("01b_mas_vendidos.csv", multi=True)
    ec_sem = por_pos("01d_vendidos_cultural_semanas.csv", multi=True)
    listas_ttl = {r["lista"]: r for r in lee_csv("01b_listas_vendidos.csv")}
    gd, pr, rb, cc = por_pos("02_goodreads.csv"), por_pos("03_prensa_resumen.csv"), por_pos("04_rebiun.csv"), por_pos("05_ccbip.csv")
    wk, wl, ol, t10 = por_pos("06_wikipedia.csv"), por_pos("06b_wikipedia_lenguas.csv"), por_pos("07_openlibrary.csv"), por_pos("09_top10.csv")
    piezas, res, lis, pre = por_pos("03_prensa.csv", True), por_pos("08_resenas.csv", True), por_pos("08_listas.csv", True), por_pos("08_premios.csv", True)
    bus = por_pos("08_busquedas.csv")
    gd_det = json.load(open(os.path.join(DATOS, "02_goodreads_detalle.json"), encoding="utf-8")) if os.path.exists(os.path.join(DATOS, "02_goodreads_detalle.json")) else {}
    cur = {}
    if os.path.exists(os.path.join(DATOS, "curacion.csv")):
        for r in lee_csv("curacion.csv"):
            cur.setdefault(int(r["pos"]), {})[r["campo"]] = r
    redes = {}
    for cod_ in REDES_ORDEN:
        p = os.path.join(DATOS, "05b_redes_%s.csv" % cod_)
        if not os.path.exists(p):
            continue
        for r in csv.DictReader(open(p, encoding="utf-8-sig")):
            redes.setdefault(int(r["pos"]), {})[r["red"]] = r
    vispera = date.fromisoformat(VISPERA)
    hoy = date.fromisoformat(FECHA_DATOS)
    libros = []
    for L in lista:
        pos = int(L["pos"])
        e = next(x for x in eds[pos] if x["principal"] == "1")
        otras = [x for x in eds[pos] if x["principal"] != "1" and x.get("isbn")]
        f_iso = e.get("fecha_iso", "")
        d0 = date.fromisoformat(f_iso)
        meses = round((hoy - d0).days / 30.44, 1)
        semanas_mercado = max(1, int(round((vispera - d0).days / 7.0)))
        o_ = of.get(pos, {})
        trad = e.get("traduccion", "").strip()
        io_ttl = e.get("idioma_original", "").strip().lower()
        io_of = o_.get("of_lengua_traduccion", "").strip().lower()
        lengua, lengua_fuente = "", ""
        if pos in cur and "lengua_original" in cur[pos]:
            lengua, lengua_fuente = cur[pos]["lengua_original"]["valor"], cur[pos]["lengua_original"]["fuente"]
        elif io_of:
            lengua, lengua_fuente = io_of, "registro oficial del ISBN"
        elif trad and io_ttl and io_ttl != "castellano":
            lengua, lengua_fuente = io_ttl, "Todostuslibros"
        b = {
            "pos": pos, "titulo": L["titulo"], "autor": L["autor"],
            "editorial": EDITORIALES.get(e["editorial_ficha"], e["editorial_ficha"]), "coleccion": e.get("coleccion", ""),
            "fecha": f_iso, "meses": meses, "semanas_mercado": semanas_mercado, "paginas": num(e.get("paginas")), "precio": e.get("precio", ""),
            "isbn": e["isbn"], "traductor": trad, "es_traduccion": bool(trad), "lengua_original": lengua, "lengua_fuente": lengua_fuente,
            "encuadernacion": e.get("encuadernacion", ""), "ilustracion": e.get("ilustracion", ""),
            "ttl": {"url": e["url"], "opiniones": num(e.get("opiniones_ttl")), "fecha": e.get("ficha_fecha", ""), "consulta_url": e.get("consulta_url", ""),
                    "librerias_ficha": num(e.get("librerias_ficha")), "librerias_listado": num(e.get("librerias")),
                    "otras": [{"isbn": o["isbn"], "editorial": EDITORIALES.get(o["editorial_ficha"], o["editorial_ficha"]), "lengua": o.get("idioma", ""),
                               "formato": o.get("encuadernacion", ""), "fecha": o.get("fecha_iso", "")} for o in otras]},
            "oficial": {"via": o_.get("of_via", ""), "titulo": o_.get("of_titulo", ""), "editorial": o_.get("of_editorial", ""), "anio": o_.get("of_anio", ""),
                        "fecha_edicion": o_.get("of_fecha_edicion", ""), "lengua": o_.get("of_lengua", ""), "lengua_traduccion": o_.get("of_lengua_traduccion", ""),
                        "url": o_.get("of_url", ""), "consulta_url": o_.get("of_consulta_url", ""), "fecha": o_.get("of_fecha", "")},
        }
        g = gd.get(pos, {}); p = pr.get(pos, {}); r = rb.get(pos, {}); c = cc.get(pos, {}); w = wk.get(pos, {}); o = ol.get(pos, {}); t = t10.get(pos, {})
        # ---- ventas
        v = ec.get(pos, {})
        en100 = next((x for x in top100.get(pos, []) if x["lista"] == "general"), None)
        b["ventas"] = {"semanas": num(v.get("ec_semanas")) or 0, "contador": num(v.get("ec_contador")) or 0, "mejor_puesto": num(v.get("ec_mejor_puesto")),
                       "categoria": v.get("ec_categoria", ""), "primera": v.get("ec_primera", ""), "ultima": v.get("ec_ultima", ""), "url": v.get("ec_url", ""),
                       "consulta_url": v.get("ec_consulta_url", ""), "listas_consultadas": num(v.get("ec_listas_consultadas")),
                       "desde": v.get("ec_desde", ""), "hasta": v.get("ec_hasta", ""),
                       "top100": num(en100["puesto"]) if en100 else None, "top100_url": listas_ttl.get("general", {}).get("url", ""),
                       "top100_semana": "%s a %s" % (listas_ttl.get("general", {}).get("semana_desde", ""), listas_ttl.get("general", {}).get("semana_hasta", "")),
                       "historia": [{"s": x["semana"], "p": num(x["puesto"]), "c": x["categoria"]} for x in sorted(ec_sem.get(pos, []), key=lambda x: x["semana"])]}
        # ---- bibliotecas públicas, red a red
        rr = redes.get(pos, {})
        filas_red, ej, prest, bibl, con, errores = [], 0, 0, 0, 0, 0
        for cod in REDES_ORDEN:
            x = rr.get(cod)
            if not x:
                continue
            tiene = x["via"] == "isbn"
            lee = cod not in REDES_SIN_EJEMPLARES
            filas_red.append({"cod": cod, "nombre": x["red_nombre"], "via": x["via"], "registros": num(x["registros"]) or 0,
                              "ejemplares": num(x["ejemplares"]) if tiene and lee else None, "prestados": num(x["prestados"]) if tiene and lee else None,
                              "bibliotecas": num(x["bibliotecas"]) if tiene and lee else None, "lee_ejemplares": lee, "fecha": x["fecha"][:10]})
            errores += x["via"] == "error"
            if tiene:
                con += 1
                if lee:
                    ej += num(x["ejemplares"]) or 0; prest += num(x["prestados"]) or 0; bibl += num(x["bibliotecas"]) or 0
        b["publicas"] = {"redes": filas_red, "redes_consultadas": len(filas_red), "redes_con_registro": con, "redes_error": errores,
                         "ejemplares": ej if con else None, "prestados": prest if con else None, "bibliotecas": bibl if con else None,
                         "tasa": round(prest / ej, 4) if ej else None}
        # ---- prensa
        mias = piezas.get(pos, [])
        ind = [x for x in mias if x["en_titular"] == "1" and x["el_pais"] == "0" and x["antes_lista"] == "1"]
        ref = [x for x in ind if x["panel"]]
        pm = {m: 0 for m in MESES}
        for x in ind:
            if x["fecha"][:7] in pm:
                pm[x["fecha"][:7]] += 1
        b["prensa"] = {"consulta": p.get("consulta", ""), "consulta_url": p.get("consulta_url", ""), "fecha": p.get("fecha_consulta", ""),
                       "devueltas": num(p.get("pr_devueltas")), "tope": p.get("pr_tope") == "1", "piezas": num(p.get("pr_piezas")), "medios": num(p.get("pr_medios")),
                       "piezas_titular": num(p.get("pr_piezas_titular")), "medios_titular": num(p.get("pr_medios_titular")),
                       "ind_piezas": len(ind), "ind_medios": len({x["medio"] for x in ind}), "ref_piezas": len(ref),
                       "panel": sorted({x["panel"] for x in ref}), "panel_con_elpais": sorted({x["panel"] for x in mias if x["en_titular"] == "1" and x["panel"]}),
                       "elpais": num(p.get("pr_elpais")) or 0, "despues": sum(1 for x in mias if x["en_titular"] == "1" and x["antes_lista"] == "0"),
                       "listas_ajenas": num(p.get("pr_listas_ajenas")) or 0, "primera": p.get("pr_primera", ""), "por_mes": [pm[m] for m in MESES],
                       "items": [{"f": x["fecha"], "m": x["medio"], "t": x["titular"], "tit": x["en_titular"] == "1", "tipo": x["tipo_titular"], "u": x["enlace_google"],
                                  "ep": x["el_pais"] == "1", "ref": bool(x["panel"]), "ant": x["antes_lista"] == "1"}
                                 for x in sorted(mias, key=lambda x: x["fecha"], reverse=True)]}
        rb_ok = r.get("rb_via") in ("isbn", "titulo_autor") and num(r.get("rb_centros"))
        b["rebiun"] = {"via": r.get("rb_via", ""), "registros": num(r.get("rb_registros")), "centros": num(r.get("rb_centros")) if rb_ok else None,
                       "codigos": [x for x in r.get("rb_codigos", "").split("|") if x] if rb_ok else [], "url": r.get("rb_url", ""),
                       "consulta_url": "https://rebiun.baratz.es/OpacDiscovery/public/home", "fecha": r.get("rb_fecha", "")}
        b["ccbip"] = {"via": c.get("cc_via", ""), "registros": num(c.get("cc_registros")), "redes": num(c.get("cc_redes")),
                      "codigos": [x for x in c.get("cc_codigos", "").split("|") if x], "consulta_url": c.get("cc_consulta_url", ""), "fecha": c.get("cc_fecha", "")}
        wl_ = wl.get(pos, {})
        wp_es = num(w.get("wa_es_vistas")) if w.get("wa_es_vistas") not in (None, "") else None
        b["wiki"] = {"a_via": w.get("wa_via", ""), "a_qid": w.get("wa_qid", ""), "a_idiomas": num(w.get("wa_idiomas")), "a_es_url": w.get("wa_es_url", ""),
                     "a_es_vistas": wp_es, "a_nacimiento": w.get("wa_nacimiento", ""), "a_pais": w.get("wa_pais", ""),
                     "a_total": num(wl_.get("wa_vistas_total")) if wl_.get("wa_vistas_total") not in (None, "") else None,
                     "a_top": [x.split(":") for x in wl_.get("wa_top_lenguas", "").split("|") if x],
                     "o_via": w.get("wo_via", ""), "o_qid": w.get("wo_qid", ""), "o_nombre": w.get("wo_nombre", ""), "o_idiomas": num(w.get("wo_idiomas")),
                     "o_vistas": num(w.get("wo_vistas")), "o_url": w.get("wo_url_principal", ""), "fecha": w.get("w_fecha", "")}
        gv = num(g.get("gd_valoraciones")) if g.get("gd_valoraciones") not in (None, "") else None
        b["gd"] = {"via": g.get("gd_via", ""), "valoraciones": gv, "media": g.get("gd_media", ""), "resenas": num(g.get("gd_resenas")),
                   "resenas_es": num(g.get("gd_resenas_es")), "estrellas": [num(x) for x in g.get("gd_estrellas", "").split("|") if x != ""],
                   "titulo_original": g.get("gd_titulo_original", ""), "url": g.get("gd_url", ""), "consulta_url": g.get("gd_consulta_url", ""), "fecha": g.get("gd_fecha", ""),
                   "premios": (gd_det.get(str(pos)) or {}).get("premios", [])}
        b["ol"] = {"via": o.get("ol_via", ""), "url": o.get("ol_url", ""), "ediciones": num(o.get("ol_ediciones")), "quiero_leer": num(o.get("ol_quiero_leer")),
                   "consulta_url": o.get("ol_consulta_url", ""), "fecha": o.get("ol_fecha", "")}
        b["t10"] = {"via": t.get("t10_via", "sin_perfil"), "url": t.get("t10_url", ""), "nombre": t.get("t10_nombre", ""), "obras": num(t.get("t10_obras")),
                    "incluidas": num(t.get("t10_incluidas")), "gd_h": num(t.get("t10_gd_h")), "cc_h": num(t.get("t10_cc_h")), "rb_h": num(t.get("t10_rb_h")),
                    "anio_min": t.get("t10_anio_min", ""), "anio_max": t.get("t10_anio_max", "")}
        campos_r = ("medio", "tipo_medio", "tipo", "autor_resena", "fecha", "titular", "url", "ambito", "valoracion", "verificacion", "nota", "enlace")
        b["resenas"] = [{k: x.get(k, "") for k in campos_r} for x in sorted(res.get(pos, []), key=lambda x: (x["tipo"] != "reseña", x["ambito"] != "es", x["fecha"]))]
        for x in b["resenas"]:
            if x["verificacion"] != "pagina_leida":
                x["nota"] = ""
        b["listas"] = [{k: x.get(k, "") for k in ("lista", "medio", "puesto", "fecha", "url", "ambito", "verificacion", "enlace")} for x in lis.get(pos, [])]
        b["premios"] = [{k: x.get(k, "") for k in ("premio", "anio", "resultado", "url", "verificacion", "enlace")} for x in pre.get(pos, [])]
        b["busquedas_ia"] = num((bus.get(pos) or {}).get("n_busquedas")) or 0
        crit = [x for x in b["resenas"] if x["tipo"] == "reseña" and x["valoracion"] in ("positiva", "mixta", "negativa")]
        b["critica"] = {"valoradas": len(crit), "positivas": sum(x["valoracion"] == "positiva" for x in crit),
                        "mixtas": sum(x["valoracion"] == "mixta" for x in crit), "negativas": sum(x["valoracion"] == "negativa" for x in crit)}
        # ---- valores de los indicadores
        bib_tot = (b["publicas"]["bibliotecas"] or 0) + (b["rebiun"]["centros"] or 0)
        sem = b["ventas"]["semanas"]
        b["v"] = {
            "bab": pos, "lib": b["ttl"]["librerias_ficha"], "pre": len(ind), "prem": b["prensa"]["ind_medios"], "bib": bib_tot,
            "ref": len(ref), "tpr": b["publicas"]["tasa"], "ven": sem,
            "bpe": b["publicas"]["ejemplares"], "bpp": b["publicas"]["prestados"], "rb": b["rebiun"]["centros"], "wp": wp_es, "gd": gv,
        }
        # las tres proporciones, con la regla de sucesión de Laplace y sin ella
        ej_ = b["publicas"]["ejemplares"] or 0; pr_ = b["publicas"]["prestados"] or 0
        w_ = max(semanas_mercado, sem)
        b["prop"] = {"ref": {"k": len(ref), "n": len(ind), "cruda": (len(ref) / len(ind)) if ind else 0.0, "laplace": (len(ref) + 1) / (len(ind) + 2)},
                     "tpr": {"k": pr_, "n": ej_, "cruda": (pr_ / ej_) if ej_ else 0.0, "laplace": (pr_ + 1) / (ej_ + 2)},
                     "ven": {"k": sem, "n": w_, "cruda": sem / w_, "laplace": (sem + 1) / (w_ + 2)}}
        libros.append(b)

    # =====================================================================================================
    # ICQ²A
    # =====================================================================================================
    crudo = {b["pos"]: {"lib": b["v"]["lib"] + 1, "pre": b["v"]["pre"] + 1, "bib": b["v"]["bib"] + 1,
                        "ref": b["prop"]["ref"]["laplace"], "tpr": b["prop"]["tpr"]["laplace"], "ven": b["prop"]["ven"]["laplace"]} for b in libros}
    sin_ajuste = {b["pos"]: {"lib": b["v"]["lib"], "pre": b["v"]["pre"], "bib": b["v"]["bib"],
                             "ref": b["prop"]["ref"]["cruda"], "tpr": b["prop"]["tpr"]["cruda"], "ven": b["prop"]["ven"]["cruda"]} for b in libros}
    base = indice(libros, crudo)
    r_icq = puestos({k: v[2] for k, v in base.items()})
    r_qn = puestos({k: v[0] for k, v in base.items()})
    r_ql = puestos({k: v[1] for k, v in base.items()})
    variantes = {"sin_ajuste": puestos({k: v[2] for k, v in indice(libros, sin_ajuste).items()}),
                 "aritmetica": puestos({k: v[2] for k, v in indice(libros, crudo, media="arit").items()})}
    for k in QN_K:
        variantes["sin_" + k] = puestos({p_: v[2] for p_, v in indice(libros, crudo, qn_k=[x for x in QN_K if x != k]).items()})
    for k in QL_K:
        variantes["sin_" + k] = puestos({p_: v[2] for p_, v in indice(libros, crudo, ql_k=[x for x in QL_K if x != k]).items()})
    # las mismas seis medidas agregadas por percentiles (media de los percentiles), como contraste del método
    pct_m = {}
    for k in QN_K + QL_K:
        s = pd.Series({b["pos"]: crudo[b["pos"]][k] for b in libros}, dtype="float")
        pct_m[k] = ((s.rank(method="average") - 0.5) / len(s) * 100).to_dict()
    variantes["percentiles"] = puestos({b["pos"]: sum(pct_m[k][b["pos"]] for k in QN_K + QL_K) / 6 for b in libros})
    solo_qn = r_qn; solo_ql = r_ql

    def clase(d):
        return "coinciden" if abs(d) <= UMBRAL_COINCIDE else ("datos_arriba" if d > 0 else "critica_arriba")

    qn_media = sum(v[0] for v in base.values()) / len(base)
    ql_media = sum(v[1] for v in base.values()) / len(base)
    lou = ["sin_" + k for k in QN_K + QL_K]
    for b in libros:
        pos = b["pos"]; qn, ql, ic, n = base[pos]
        d = pos - r_icq[pos]
        alt = [variantes[k][pos] for k in lou]
        b["icq"] = {"valor": round(ic * 100, 2), "qn": round(qn * 100, 2), "ql": round(ql * 100, 2), "puesto": r_icq[pos], "puesto_qn": r_qn[pos], "puesto_ql": r_ql[pos],
                    "norm": {k: round(n[k], 4) for k in n}, "d": d, "clase": clase(d),
                    "min": min(alt + [r_icq[pos]]), "max": max(alt + [r_icq[pos]]),
                    "firme": all(clase(pos - a) == clase(d) for a in alt),
                    "var": {k: variantes[k][pos] for k in variantes},
                    "cuadrante": ("A" if qn >= qn_media and ql >= ql_media else "B" if qn >= qn_media else "C" if ql >= ql_media else "D")}
        b["v"]["icq"] = b["icq"]["valor"]; b["v"]["qn"] = b["icq"]["qn"]; b["v"]["ql"] = b["icq"]["ql"]

    # ---- puestos, percentiles y tramos de cada medida
    DIM = ["lib", "pre", "bib", "ref", "tpr", "ven", "bpe", "bpp", "rb", "wp", "gd", "icq", "qn", "ql"]
    n_dato = {}
    for k in DIM:
        if k in ("ref", "tpr"):      # se ordenan por la proporción (Laplace), no por el recuento
            s = pd.Series({b["pos"]: b["prop"][k]["laplace"] for b in libros}, dtype="float")
        else:
            s = pd.Series({b["pos"]: b["v"][k] for b in libros if b["v"][k] is not None}, dtype="float")
        n_dato[k] = int(len(s))
        rk = s.rank(ascending=False, method="min")
        if len(s) < 10:
            rk = rk.iloc[0:0]
        for b in libros:
            if b["pos"] in rk.index:
                r_ = int(rk[b["pos"]]); n = len(s)
                b.setdefault("r", {})[k] = r_
                b.setdefault("tramo", {})[k] = 3 if r_ <= 3 else 2 if r_ <= 10 else 1 if r_ <= 25 else 0
            else:
                b.setdefault("r", {})[k] = None; b.setdefault("tramo", {})[k] = None
    for b in libros:
        b["r"]["bab"] = b["pos"]
        b["tramo"]["bab"] = 3 if b["pos"] <= 3 else 2 if b["pos"] <= 10 else 1 if b["pos"] <= 25 else 0
        b["cabeza"] = [k for k, _, _ in MEDIDAS if b["r"][k] is not None and b["r"][k] <= 10]

    # =====================================================================================================
    # control de confianza de las fuentes, por libro
    # =====================================================================================================
    corroborado = set(range(1, 11)) | {12, 46}
    for b in libros:
        F = []

        def fu(id_, nombre, que, enlace, resultado, conf, fecha="", url="", nota=""):
            F.append({"id": id_, "fuente": nombre, "que": que, "enlace": enlace, "resultado": resultado, "conf": conf, "fecha": (fecha or "")[:10], "url": url, "nota": nota})

        fu("bab", "Babelia (El País)", "Puesto en «Los 50 mejores libros de 2026»", "lectura del gráfico publicado, hecha dos veces",
           "puesto %d" % b["pos"], "alta", FECHA_LISTA, "",
           "Dos lecturas del gráfico, hechas por separado con IA, coinciden; el puesto está además contrastado con una segunda fuente." if b["pos"] in corroborado else
           "Dos lecturas del gráfico, hechas por separado con IA, coinciden. El artículo original no se ha consultado directamente.")
        fu("ttl", "Todostuslibros (CEGAL)", "Edición española y librerías con el libro disponible", "título y autor exactos; ficha por ISBN",
           "ISBN %s · %s librerías" % (b["isbn"], mil(b["v"]["lib"])), "alta", b["ttl"]["fecha"], b["ttl"]["url"],
           "La web da otra cifra más baja en sus listados (%s); se usa la de la ficha del libro." % mil(b["ttl"]["librerias_listado"]))
        o = b["oficial"]
        if o["via"] == "isbn":
            fu("of", "Registro oficial del ISBN", "Título, editorial, año y lengua (Ministerio de Cultura)", "ISBN exacto",
               "%s · %s · %s" % (o["editorial"], o["anio"], ("traducido del " + o["lengua_traduccion"].lower()) if o["lengua_traduccion"] else "sin lengua de traducción"),
               "alta", o["fecha"], o["url"] or o["consulta_url"])
        elif o["via"] == "isbn_no_espanol":
            fu("of", "Registro oficial del ISBN", "Título, editorial, año y lengua (Ministerio de Cultura)", "ISBN exacto", "no procede: ISBN no español", "sin_dato", FECHA_DATOS, "",
               "El registro solo recoge libros con ISBN español.")
        else:
            fu("of", "Registro oficial del ISBN", "Título, editorial, año y lengua (Ministerio de Cultura)", "ISBN exacto", "sin registro", "sin_dato", o["fecha"], o["consulta_url"],
               "El ISBN todavía no figura en la base de datos del Ministerio.")
        v = b["ventas"]
        if v["semanas"]:
            fu("ec", "El Cultural: los libros más vendidos", "Semanas en las listas semanales de 2026", "título y autor exactos en la lista",
               "%d semana%s · mejor puesto, %d.º en %s" % (v["semanas"], "" if v["semanas"] == 1 else "s", v["mejor_puesto"], v["categoria"]), "alta", FECHA_DATOS, v["url"])
        else:
            fu("ec", "El Cultural: los libros más vendidos", "Semanas en las listas semanales de 2026", "título y autor exactos en la lista",
               "no aparece en ninguna de las %s listas" % v["listas_consultadas"], "alta", FECHA_DATOS, v["consulta_url"], "Es un cero observado: se leyeron todas las listas del año.")
        fu("t100", "Todostuslibros: los 100 más vendidos", "Puesto en la lista semanal de las librerías", "ISBN exacto",
           ("puesto %d de 100" % v["top100"]) if v["top100"] else "fuera de los 100", "alta", FECHA_DATOS, v["top100_url"], "Semana del %s." % v["top100_semana"])
        p = b["prensa"]
        fu("pr", "Google Noticias", "Piezas de prensa que nombran el libro", "consulta de texto: título y autor entre comillas",
           ("%s piezas con el libro o el autor en el titular, en %s medios" % (mil(p["piezas_titular"]), mil(p["medios_titular"]))) if p["piezas_titular"] else "ninguna pieza con el libro en el titular",
           "media", p["fecha"], p["consulta_url"],
           "Es lo que el buscador devuelve (tope de 100 piezas%s). Para el índice se cuentan %s: sin El País y hasta el %s." % (", alcanzado" if p["tope"] else "", mil(p["ind_piezas"]), "11-12-2026"))
        pb = b["publicas"]
        if pb["redes_con_registro"]:
            fu("bp", "Catálogos de bibliotecas públicas (9 redes)", "Ejemplares, bibliotecas y ejemplares prestados", "ISBN exacto en el registro de cada red",
               "%d de %d redes · %s ejemplares · %s prestados" % (pb["redes_con_registro"], pb["redes_consultadas"], mil(pb["ejemplares"]), mil(pb["prestados"])), "alta", FECHA_DATOS, "",
               "Andalucía, Aragón, Asturias, Cantabria, Castilla y León, Castilla-La Mancha, Galicia, Madrid y Navarra. Las demás redes no se pudieron consultar: es un mínimo.")
        else:
            fu("bp", "Catálogos de bibliotecas públicas (9 redes)", "Ejemplares, bibliotecas y ejemplares prestados", "ISBN exacto en el registro de cada red", "sin registro", "sin_dato", FECHA_DATOS, "")
        r = b["rebiun"]
        if r["via"] == "isbn":
            fu("rb", "REBIUN", "Centros universitarios y de investigación con ejemplar", "ISBN exacto", "%s centros" % r["centros"], "alta", r["fecha"], r["url"])
        elif r["via"] == "titulo_autor":
            fu("rb", "REBIUN", "Centros universitarios y de investigación con ejemplar", "título y autor (registro único de 2025-2026)", "%s centros" % r["centros"], "media", r["fecha"], r["url"])
        elif r["via"] == "dudoso":
            fu("rb", "REBIUN", "Centros universitarios y de investigación con ejemplar", "título y autor", "coincidencia dudosa, descartada", "baja", r["fecha"], r["consulta_url"],
               "El ISBN no da resultados y la búsqueda por título devuelve varios registros que no se pueden distinguir con seguridad.")
        else:
            fu("rb", "REBIUN", "Centros universitarios y de investigación con ejemplar", "ISBN exacto; después título y autor", "sin registro", "sin_dato", r["fecha"], r["consulta_url"])
        c = b["ccbip"]
        if c["registros"]:
            fu("cc", "CCBIP", "Catálogo colectivo de bibliotecas públicas", "ISBN del registro",
               "%s registro%s en %s red%s (%s)" % (c["registros"], "" if c["registros"] == 1 else "s", c["redes"], "" if c["redes"] == 1 else "es", ", ".join(c["codigos"])),
               "alta", c["fecha"], c["consulta_url"], "Va con retraso en los libros de 2026; por eso se consultó cada red por separado.")
        else:
            fu("cc", "CCBIP", "Catálogo colectivo de bibliotecas públicas", "título y autor; se exige el ISBN en el registro", "sin registro", "sin_dato", c["fecha"], c["consulta_url"],
               "Va con retraso en los libros de 2026; por eso se consultó cada red por separado.")
        w = b["wiki"]
        if w["a_qid"]:
            ok_t10 = b["t10"]["via"] == "wikidata"
            dudosa = not w["a_via"].startswith("eswiki") and not w["a_idiomas"] and not w["a_nacimiento"]
            fu("wa", "Wikipedia y Wikidata (autor)", "Artículo del autor: vistas de 2026 y lenguas", "nombre exacto del artículo y ocupación compatible" if w["a_via"].startswith("eswiki") else "nombre exacto en Wikidata y ocupación compatible",
               ("%s vistas en es.wikipedia · %s lenguas" % (mil(w["a_es_vistas"]), w["a_idiomas"])) if w["a_es_vistas"] is not None else "entidad %s, sin artículo en español · %s lenguas" % (w["a_qid"], w["a_idiomas"]),
               "alta" if ok_t10 or w["a_via"].startswith("eswiki") else "baja" if dudosa else "media", w["fecha"], w["a_es_url"] or "https://www.wikidata.org/wiki/" + w["a_qid"],
               "Mismo identificador de Wikidata que su perfil de Letralia TOP10." if ok_t10 else
               "Entidad con ese nombre, pero sin artículo, año de nacimiento ni país que permitan confirmar que es la misma persona." if dudosa else "")
        else:
            fu("wa", "Wikipedia y Wikidata (autor)", "Artículo del autor: vistas de 2026 y lenguas", "nombre exacto y ocupación compatible",
               "sin artículo con ese nombre exacto" if w["a_via"] != "ambiguo" else "varias personas con ese nombre", "sin_dato" if w["a_via"] != "ambiguo" else "baja", FECHA_DATOS, "")
        if w["o_qid"]:
            fu("wo", "Wikipedia y Wikidata (obra)", "Artículo de la obra: vistas de 2026 en todas las lenguas", "obra de ese autor en Wikidata con el mismo título",
               "%s vistas en %s lengua%s" % (mil(w["o_vistas"]), w["o_idiomas"], "" if w["o_idiomas"] == 1 else "s") if w["o_idiomas"] else "entidad %s sin artículos" % w["o_qid"], "alta", w["fecha"],
               w["o_url"] or "https://www.wikidata.org/wiki/" + w["o_qid"])
        else:
            fu("wo", "Wikipedia y Wikidata (obra)", "Artículo de la obra", "obra de ese autor en Wikidata con el mismo título", "sin artículo de la obra", "sin_dato", w["fecha"] or FECHA_DATOS, "")
        g = b["gd"]
        if g["valoraciones"] is not None:
            fu("gd", "Goodreads (GD)", "Valoraciones, media y reseñas de la obra (todas las ediciones y lenguas)", "ISBN" if g["via"].startswith("isbn") else "título y autor",
               "%s valoraciones · media %s" % (mil(g["valoraciones"]), str(g["media"]).replace(".", ",")), "alta" if g["via"].startswith("isbn") or g["via"] == "fichero_aportado" else "media", g["fecha"], g["url"],
               "La cifra suma todas las ediciones y lenguas de la obra, no solo la española.")
        else:
            fu("gd", "Goodreads (GD)", "Valoraciones, media y reseñas de lectores", "—", "no consultable", "no_consultable", FECHA_DATOS, g["consulta_url"],
               "El sitio activó tres veces su control anti-bots ante las consultas automáticas y no se ha esquivado.")
        o = b["ol"]
        if o["via"] == "isbn":
            fu("ol", "Open Library", "Ficha de la edición, ediciones y lectores", "ISBN exacto", "con ficha · %s edición%s enlazada%s" % (o["ediciones"], "" if o["ediciones"] == 1 else "es", "" if o["ediciones"] == 1 else "s"), "alta", o["fecha"], o["url"])
        else:
            fu("ol", "Open Library", "Ficha de la edición, ediciones y lectores", "ISBN exacto", "sin ficha", "sin_dato", o["fecha"], o["consulta_url"])
        n_el = len(b["resenas"]) + len(b["listas"]) + len(b["premios"])
        comp = sum(1 for x in b["resenas"] + b["listas"] + b["premios"] if x["enlace"].startswith("comprobado"))
        if n_el:
            fu("ia", "Búsqueda web asistida por IA", "Reseñas, entrevistas, otras listas y premios", "búsqueda por título y autor; cada enlace se comprueba después",
               "%d elementos · %d enlaces comprobados" % (n_el, comp), "media" if comp >= n_el * 0.7 else "baja", FECHA_DATOS, "",
               "Cobertura parcial: el buscador limitó el número de consultas (%d para este libro)." % b["busquedas_ia"])
        else:
            fu("ia", "Búsqueda web asistida por IA", "Reseñas, entrevistas, otras listas y premios", "búsqueda por título y autor", "nada localizado", "sin_dato", FECHA_DATOS, "",
               "Cobertura parcial: el buscador limitó el número de consultas (%d para este libro). No significa que no haya reseñas." % b["busquedas_ia"])
        t = b["t10"]
        if t["via"] in ("wikidata", "nombre_exacto"):
            fu("t10", "Letralia TOP10", "Trayectoria del autor en la ficción editada en España, 2001-2025", "mismo identificador de Wikidata" if t["via"] == "wikidata" else "nombre exacto",
               "%s obras en el corpus · %s en el top 10 %%" % (t["obras"], t["incluidas"]), "alta" if t["via"] == "wikidata" else "media", "2026-12-11", t["url"])
        else:
            fu("t10", "Letralia TOP10", "Trayectoria del autor en la ficción editada en España, 2001-2025", "identificador de Wikidata o nombre exacto", "sin perfil", "sin_dato", "2026-12-11", "",
               "Letralia TOP10 solo recoge autores con ficción en el top 10 % entre 2001 y 2025.")
        b["fuentes"] = F
        b["sello"] = {"consultadas": len(F), "con_dato": sum(1 for x in F if x["conf"] in ("alta", "media", "baja")),
                      **{k: sum(1 for x in F if x["conf"] == k) for k in ("alta", "media", "baja", "sin_dato", "no_consultable")}}

    # =====================================================================================================
    # resumen del conjunto y comparación con Babelia
    # =====================================================================================================
    df = pd.DataFrame([{"pos": b["pos"], "meses": b["meses"], "r_icq": b["icq"]["puesto"], "d": b["icq"]["d"],
                        **{k: b["v"].get(k) for k in ("lib", "pre", "bib", "ven", "bpe", "bpp", "rb", "wp", "icq", "qn", "ql")},
                        "ref": b["prop"]["ref"]["laplace"], "tpr": b["prop"]["tpr"]["laplace"], "pven": b["prop"]["ven"]["laplace"]} for b in libros])
    n = len(libros)

    def rho(a, c_, signo=1):
        d = df[[a, c_]].dropna()
        return {"rho": round(float(signo * d[a].corr(d[c_], method="spearman")), 2), "n": int(len(d))}

    # con Babelia: signo invertido para que rho positivo signifique «mejor puesto, valor más alto»
    corr_bab = {k: rho("pos", k, -1) for k in ("icq", "qn", "ql", "lib", "pre", "bib", "ref", "tpr", "pven", "ven", "bpe", "bpp", "rb", "wp")}
    corr_dim = {"qn_ql": rho("qn", "ql"), **{"qn_" + k: rho("qn", k) for k in ("lib", "pre", "bib")}, **{"ql_" + k: rho("ql", k) for k in ("ref", "tpr", "pven")},
                **{"qn_" + k: rho("qn", k) for k in ("ref", "tpr", "pven")}, **{"ql_" + k: rho("ql", k) for k in ("lib", "pre", "bib")}}
    corr_meses = {k: rho("meses", k) for k in ("lib", "pre", "bib", "rb", "icq", "qn", "ql")}
    pos_l = [b["pos"] for b in libros]; ric = [b["icq"]["puesto"] for b in libros]
    top = lambda k: {b["pos"] for b in libros if b["icq"]["puesto"] <= k}
    dabs = [abs(b["icq"]["d"]) for b in libros]
    comp = {
        "rho": round(float(df["pos"].corr(df["r_icq"], method="spearman")), 2), "tau": round(kendall(pos_l, ric), 2), "n": n,
        "umbral_rho": round(1.96 / math.sqrt(n - 1), 2),
        "top3": len(top(3) & set(range(1, 4))), "top5": len(top(5) & set(range(1, 6))), "top10": len(top(10) & set(range(1, 11))), "top25": len(top(25) & set(range(1, 26))),
        "azar_top10": round(10 * 10 / n, 1), "azar_top25": round(25 * 25 / n, 1),
        "dif_media": round(sum(dabs) / n, 1), "dif_mediana": float(pd.Series(dabs).median()), "azar_dif_media": round((n * n - 1) / (3 * n), 1),
        "dentro5": sum(1 for x in dabs if x <= 5), "dentro10": sum(1 for x in dabs if x <= 10), "mas20": sum(1 for x in dabs if x > 20),
        "clases": {k: sum(1 for b in libros if b["icq"]["clase"] == k) for k in ("coinciden", "datos_arriba", "critica_arriba")},
        "firmes": {k: sum(1 for b in libros if b["icq"]["clase"] == k and b["icq"]["firme"]) for k in ("coinciden", "datos_arriba", "critica_arriba")},
        "mismo_primero": libros[0]["icq"]["puesto"] == 1,
        "primero_icq": next(b["pos"] for b in libros if b["icq"]["puesto"] == 1),
        "cuadrantes": {q: {"n": sum(1 for b in libros if b["icq"]["cuadrante"] == q),
                           "bab_medio": round(sum(b["pos"] for b in libros if b["icq"]["cuadrante"] == q) / max(1, sum(1 for b in libros if b["icq"]["cuadrante"] == q)), 1)}
                       for q in "ABCD"},
        "qn_media": round(qn_media * 100, 2), "ql_media": round(ql_media * 100, 2),
        "variantes": {k: {"rho_bab": round(float(pd.Series(pos_l).corr(pd.Series([variantes[k][p_] for p_ in pos_l]), method="spearman")), 2),
                          "rho_icq": round(float(pd.Series(ric).corr(pd.Series([variantes[k][p_] for p_ in pos_l]), method="spearman")), 2),
                          "top10": len({p_ for p_ in pos_l if variantes[k][p_] <= 10} & top(10))} for k in variantes},
        "solo_qn_rho": round(float(pd.Series(pos_l).corr(pd.Series([r_qn[p_] for p_ in pos_l]), method="spearman")), 2),
        "solo_ql_rho": round(float(pd.Series(pos_l).corr(pd.Series([r_ql[p_] for p_ in pos_l]), method="spearman")), 2),
        "por_tipo": {"traducciones": {"n": sum(1 for b in libros if b["es_traduccion"]), "d_medio": round(sum(b["icq"]["d"] for b in libros if b["es_traduccion"]) / max(1, sum(1 for b in libros if b["es_traduccion"])), 1)},
                     "originales": {"n": sum(1 for b in libros if not b["es_traduccion"]), "d_medio": round(sum(b["icq"]["d"] for b in libros if not b["es_traduccion"]) / max(1, sum(1 for b in libros if not b["es_traduccion"])), 1)}},
    }
    todas_res = [x for b in libros for x in b["resenas"]]
    todos_el = [x for b in libros for x in b["resenas"] + b["listas"] + b["premios"]]
    red_res = {}
    for cod in REDES_ORDEN:
        xs = [x for b in libros for x in b["publicas"]["redes"] if x["cod"] == cod]
        red_res[cod] = {"nombre": xs[0]["nombre"] if xs else cod, "con_registro": sum(1 for x in xs if x["via"] == "isbn"),
                        "ejemplares": sum(x["ejemplares"] or 0 for x in xs), "prestados": sum(x["prestados"] or 0 for x in xs), "lee": cod not in REDES_SIN_EJEMPLARES}
    resumen = {
        "fecha_datos": FECHA_DATOS, "fecha_lista": FECHA_LISTA, "vispera": VISPERA, "libros": n, "n_dato": {**n_dato, "bab": 50},
        "mediana": {k: (float(df[k].median()) if df[k].notna().any() else None) for k in ("lib", "pre", "bib", "ven", "bpe", "bpp", "rb", "wp", "icq", "qn", "ql")},
        "maximo": {k: (float(df[k].max()) if df[k].notna().any() else None) for k in ("lib", "pre", "bib", "ven", "bpe", "bpp", "rb", "wp", "icq", "qn", "ql")},
        "max_prop": {k: round(max(b["prop"][k]["laplace"] for b in libros), 4) for k in ("ref", "tpr", "ven")},
        "suma": {"bpe": int(df["bpe"].sum()), "bpp": int(df["bpp"].sum()), "pre": int(df["pre"].sum()), "lib": int(df["lib"].sum())},
        "corr_babelia": corr_bab, "corr_dim": corr_dim, "corr_meses": corr_meses, "comparacion": comp,
        "medidas": [{"k": k, "dim": d_, "nombre": nm} for k, d_, nm in MEDIDAS],
        "prensa_piezas": int(sum(b["prensa"]["piezas"] or 0 for b in libros)), "prensa_titular": int(sum(b["prensa"]["piezas_titular"] or 0 for b in libros)),
        "prensa_ind": int(sum(b["prensa"]["ind_piezas"] for b in libros)), "prensa_medios": len({x["m"] for b in libros for x in b["prensa"]["items"]}),
        "prensa_elpais": int(sum(b["prensa"]["elpais"] for b in libros)), "prensa_despues": int(sum(b["prensa"]["despues"] for b in libros)),
        "ventas_con_semanas": sum(1 for b in libros if b["ventas"]["semanas"]), "ventas_listas": libros[0]["ventas"]["listas_consultadas"],
        "ventas_top100": sum(1 for b in libros if b["ventas"]["top100"]), "ventas_top100_semana": libros[0]["ventas"]["top100_semana"],
        "redes": red_res,
        "resenas": len(todas_res), "resenas_criticas": sum(1 for x in todas_res if x["tipo"] == "reseña"),
        "resenas_valoradas": sum(b["critica"]["valoradas"] for b in libros), "resenas_positivas": sum(b["critica"]["positivas"] for b in libros),
        "resenas_mixtas": sum(b["critica"]["mixtas"] for b in libros), "resenas_negativas": sum(b["critica"]["negativas"] for b in libros),
        "listas": sum(len(b["listas"]) for b in libros), "premios": sum(len(b["premios"]) for b in libros),
        "enlaces": len(todos_el), "enlaces_comprobados": sum(1 for x in todos_el if x["enlace"].startswith("comprobado")),
        "busquedas_ia": sum(b["busquedas_ia"] for b in libros),
        "traducciones": sum(1 for b in libros if b["es_traduccion"]), "editoriales": len({b["editorial"] for b in libros}),
        "cobertura": {
            "ttl": 50, "of": sum(1 for b in libros if b["oficial"]["via"] == "isbn"), "ec": sum(1 for b in libros if b["ventas"]["semanas"]),
            "t100": sum(1 for b in libros if b["ventas"]["top100"]), "pr": sum(1 for b in libros if b["prensa"]["piezas_titular"]),
            "bp": sum(1 for b in libros if b["publicas"]["redes_con_registro"]), "rb": n_dato["rb"],
            "cc": sum(1 for b in libros if b["ccbip"]["registros"]), "wa": sum(1 for b in libros if b["wiki"]["a_qid"]), "wa_es": n_dato["wp"],
            "wo": sum(1 for b in libros if b["wiki"]["o_qid"]), "gd": n_dato["gd"], "ol": sum(1 for b in libros if b["ol"]["via"] == "isbn"),
            "ia": sum(1 for b in libros if b["resenas"] or b["listas"] or b["premios"]), "t10": sum(1 for b in libros if b["t10"]["url"]),
        },
        "confianza": {k: sum(b["sello"][k] for b in libros) for k in ("alta", "media", "baja", "sin_dato", "no_consultable")},
        "fuentes_por_libro": libros[0]["sello"]["consultadas"], "meses": MESES,
    }
    obj = {"resumen": resumen, "libros": libros}
    with open(os.path.join(DATOS, "top50.json"), "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
    os.makedirs(os.path.join(WEB, "datos"), exist_ok=True)
    with open(os.path.join(WEB, "datos", "top50.js"), "w", encoding="utf-8") as f:
        f.write("window.TOP50 = " + json.dumps(obj, ensure_ascii=False, separators=(",", ":")) + ";\n")
    plano = [{"puesto_babelia": b["pos"], "titulo": b["titulo"], "autor": b["autor"], "editorial": b["editorial"], "fecha_publicacion": b["fecha"], "isbn": b["isbn"],
              "traduccion": int(b["es_traduccion"]), "lengua_original": b["lengua_original"],
              "icq2a": b["icq"]["valor"], "icq2a_puesto": b["icq"]["puesto"], "qn": b["icq"]["qn"], "ql": b["icq"]["ql"], "diferencia_babelia_menos_icq2a": b["icq"]["d"],
              "clase": b["icq"]["clase"], "puesto_minimo_variantes": b["icq"]["min"], "puesto_maximo_variantes": b["icq"]["max"], "cuadrante": b["icq"]["cuadrante"],
              "librerias": b["v"]["lib"], "prensa_piezas": b["v"]["pre"], "prensa_medios": b["v"]["prem"], "bibliotecas_con_el_libro": b["v"]["bib"],
              "prensa_referencia_piezas": b["v"]["ref"], "prensa_referencia_proporcion": round(b["prop"]["ref"]["laplace"], 4),
              "prestamo_tasa": round(b["prop"]["tpr"]["laplace"], 4), "ventas_semanas": b["v"]["ven"], "ventas_proporcion_semanas": round(b["prop"]["ven"]["laplace"], 4),
              "publicas_ejemplares": b["v"]["bpe"], "publicas_prestados": b["v"]["bpp"], "publicas_redes_con_registro": b["publicas"]["redes_con_registro"],
              "rebiun_centros": b["v"]["rb"], "wikipedia_autor_vistas_es_2026": b["v"]["wp"], "wikipedia_autor_vistas_todas_lenguas_2026": b["wiki"]["a_total"],
              "gd_valoraciones": b["v"]["gd"], "ventas_mejor_puesto": b["ventas"]["mejor_puesto"], "top100_librerias_puesto": b["ventas"]["top100"],
              "prensa_piezas_total_titular": b["prensa"]["piezas_titular"], "prensa_piezas_el_pais": b["prensa"]["elpais"],
              "resenas_localizadas": len(b["resenas"]), "criticas_valoradas": b["critica"]["valoradas"], "criticas_positivas": b["critica"]["positivas"],
              "otras_listas": len(b["listas"]), "premios_obra": len(b["premios"]), "en_cabeza": "|".join(b["cabeza"]),
              "autor_en_letralia_top10": int(bool(b["t10"]["url"])), "fuentes_con_dato": b["sello"]["con_dato"], "fuentes_confianza_alta": b["sello"]["alta"]} for b in libros]
    escribe_csv("top50.csv", plano)
    for nm in ("top50.csv", "03_prensa.csv", "08_resenas.csv", "08_listas.csv", "08_premios.csv", "01_ediciones.csv", "01d_vendidos_cultural_semanas.csv"):
        shutil.copy(os.path.join(DATOS, nm), os.path.join(WEB, "datos", nm))
    with open(os.path.join(DATOS, "05b_redes_publicas.csv"), "w", encoding="utf-8-sig", newline="") as f:
        wri = csv.writer(f)
        wri.writerow(["puesto_babelia", "titulo", "red", "red_nombre", "via", "registros", "ejemplares", "prestados", "bibliotecas", "fecha"])
        for b in libros:
            for x in b["publicas"]["redes"]:
                wri.writerow([b["pos"], b["titulo"], x["cod"], x["nombre"], x["via"], x["registros"], "" if x["ejemplares"] is None else x["ejemplares"],
                              "" if x["prestados"] is None else x["prestados"], "" if x["bibliotecas"] is None else x["bibliotecas"], x["fecha"]])
    shutil.copy(os.path.join(DATOS, "05b_redes_publicas.csv"), os.path.join(WEB, "datos", "05b_redes_publicas.csv"))
    print(json.dumps({"comparacion": comp, "corr_babelia": corr_bab, "qn_ql": corr_dim["qn_ql"], "cobertura": resumen["cobertura"], "confianza": resumen["confianza"]}, ensure_ascii=False))
    print("ICQ²A, diez primeros:", [(b["icq"]["puesto"], b["pos"], b["titulo"][:18], b["icq"]["valor"]) for b in sorted(libros, key=lambda b: b["icq"]["puesto"])[:10]])
    print("tamaño top50.js: %.0f KB" % (os.path.getsize(os.path.join(WEB, "datos", "top50.js")) / 1024))


if __name__ == "__main__":
    main()
