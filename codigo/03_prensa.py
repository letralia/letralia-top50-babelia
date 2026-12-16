# -*- coding: utf-8 -*-
"""03 · Prensa: piezas periodísticas que nombran el libro, según Google Noticias (RSS).

Una consulta idéntica por libro: "<título>" + apellido(s) del autor, edición España en español.
Google Noticias devuelve como máximo 100 piezas por consulta. Se guardan todas y se marcan las que
nombran el título o al autor en el titular (criterio estricto, el que se usa en los indicadores).
Además del recuento total se calcula una medida independiente de la lista de Babelia (sin las piezas de El País y
solo hasta el 11-12-2026, víspera de su publicación), la presencia en un panel fijo de 12 medios de referencia y las
listas y selecciones de otros medios en las que el buscador encuentra el libro.
Entrada: datos/00_lista_babelia.csv · Salida: datos/03_prensa.csv (una fila por pieza), datos/03_prensa_resumen.csv,
datos/03_prensa_listas.csv
"""
import html, re, urllib.parse
from datetime import datetime
from email.utils import parsedate_to_datetime
from _comun import Sesion, lee_csv, escribe_csv, norm

S = Sesion("google_noticias", pausa=2.0)
DESDE, HASTA = "2025-09-01", "2026-12-13"   # ventana: del otoño anterior (originales y adelantos) a la fecha de consulta
RE_LISTA = re.compile(r"mejores libros|libros del ano|mejores novelas|mejores ensayos|mejores comics|lo mejor de(l ano| 2026)|"
                      r"los \d+ (mejores )?libros|libros (mas )?destacados|best books|books of the year|lecturas del ano|libros para regalar")
RE_CRIT = re.compile(r"\b(critica|resena|review)\b")
RE_ENTR = re.compile(r"\b(entrevista|interview)\b|^[^:]{3,60}: [\"«“‘']")
AGREGADORES = {"msn", "msn com", "yahoo", "yahoo noticias", "google news"}
# La lista de Babelia se publicó el 12-12-2026: las piezas de ese día en adelante pueden ser efecto de la lista.
ANTES_DE_LA_LISTA = "2026-12-11"
EL_PAIS = {"el pais"}
# Panel de medios de referencia. Se eligió a la vista de los medios más frecuentes en el conjunto de los 50 libros (no
# libro a libro) y antes de calcular el índice. Es una decisión de los autores del prototipo: diarios generalistas de difusión
# nacional, radiotelevisión pública, la radio generalista de mayor audiencia y una revista literaria digital.
PANEL = {"el pais": "El País", "el mundo": "El Mundo", "abc": "ABC", "la vanguardia": "La Vanguardia", "el periodico": "El Periódico",
         "la razon": "La Razón", "el espanol": "El Español (El Cultural)", "eldiario es": "elDiario.es", "el confidencial": "El Confidencial",
         "rtve es": "RTVE", "cadena ser": "Cadena SER", "zenda": "Zenda"}


def consulta(L):
    titulo = L["titulo"].split(":")[0].split(". ")[0] if len(L["titulo"]) > 40 else L["titulo"].split(":")[0]
    apell = L["autor"].replace("S. ", "").split()
    # apellido(s): todo menos el primer nombre; «David B.» y nombres de una sola pieza van enteros
    ap = " ".join(apell[1:]) if len(apell) > 1 and len(apell[-1]) > 2 else L["autor"]
    if L["autor"] in ("Paco Roca", "Jon Bilbao", "Borja González", "Vicente Luis Mora", "Ana Garriga", "Carmen Guillén",
                      "Marta San Miguel", "Sara Barquinero", "Elena Medel", "Andrea Abreu", "Pol Guasch", "Lea Ypi",
                      "Manuel Vilas", "Manuel Longares", "Jorge Volpi", "Daniel Verdú", "Xavier Nueno", "Mercedes Cabrera",
                      "Antonio Hitos", "Jorie Graham", "Luis Landero", "Lucrecia Martel", "Anna Caballé", "Eider Rodríguez"):
        ap = L["autor"]
    return '"%s" "%s"' % (titulo, ap), titulo, ap


def main():
    lista = lee_csv("00_lista_babelia.csv")
    piezas, resumen = [], []
    for L in lista:
        pos = int(L["pos"])
        q, titulo, ap = consulta(L)
        url = "https://news.google.com/rss/search?q=%s&hl=es&gl=ES&ceid=ES:es" % urllib.parse.quote_plus(q)
        meta, x = S.pide("n%02d" % pos, url)
        tn, an = norm(titulo), norm(ap)
        ap_clave = [w for w in an.split() if len(w) >= 4] or an.split()
        n_tot = n_vent = n_tit = 0
        medios, medios_tit, vistos = set(), set(), set()
        for it in re.findall(r"(?s)<item>(.*?)</item>", x):
            n_tot += 1
            t = html.unescape(re.sub(r"<[^>]+>", "", (re.search(r"(?s)<title>(.*?)</title>", it) or [0, ""])[1]))
            s = re.search(r'<source url="([^"]*)">(.*?)</source>', it)
            medio = html.unescape(s.group(2)) if s else ""
            medio_url = s.group(1) if s else ""
            if medio and t.endswith(" - " + medio):
                t = t[: -len(" - " + medio)]
            try:
                f = parsedate_to_datetime(re.search(r"<pubDate>(.*?)</pubDate>", it).group(1)).date().isoformat()
            except Exception:
                f = ""
            enlace = (re.search(r"<link>(.*?)</link>", it) or [0, ""])[1]
            if not f or f < DESDE or f > HASTA:
                continue
            clave = (norm(t), norm(medio))
            if clave in vistos or norm(medio) in AGREGADORES:
                continue
            vistos.add(clave)
            n_vent += 1
            tt = norm(t)
            en_titular = (tn in tt) or all(w in tt.split() for w in ap_clave[-1:])
            tipo = "lista" if RE_LISTA.search(tt) else "critica" if RE_CRIT.search(tt) else "entrevista" if RE_ENTR.search(t) or RE_ENTR.search(tt) else "otra"
            medios.add(medio)
            if en_titular:
                n_tit += 1; medios_tit.add(medio)
            mn = norm(medio)
            piezas.append({"pos": pos, "fecha": f, "medio": medio, "medio_url": medio_url, "titular": t,
                           "en_titular": int(en_titular), "tipo_titular": tipo, "panel": PANEL.get(mn, ""), "el_pais": int(mn in EL_PAIS),
                           "antes_lista": int(f <= ANTES_DE_LA_LISTA), "sobre_babelia": int("babelia" in tt), "enlace_google": enlace})
        mias = [p for p in piezas if p["pos"] == pos]
        resumen.append({
            "pos": pos, "titulo": L["titulo"], "consulta": q, "consulta_url": url, "fecha_consulta": meta["fecha"], "http": meta["http"],
            "pr_devueltas": n_tot, "pr_tope": int(n_tot >= 100), "pr_piezas": n_vent, "pr_medios": len(medios),
            "pr_piezas_titular": n_tit, "pr_medios_titular": len(medios_tit),
            "pr_listas": sum(1 for p in mias if p["tipo_titular"] == "lista"),
            "pr_criticas_titular": sum(1 for p in mias if p["tipo_titular"] == "critica" and p["en_titular"]),
            "pr_primera": min([p["fecha"] for p in mias if p["en_titular"]] or [""]),
        })
        # medida independiente de la lista: sin El País y solo hasta la víspera de la publicación de la lista
        ind = [p for p in mias if p["en_titular"] and not p["el_pais"] and p["antes_lista"]]
        ajenas = [p for p in mias if p["tipo_titular"] == "lista" and not p["el_pais"] and not p["sobre_babelia"]]
        resumen[-1].update({
            "pr_ind_piezas": len(ind), "pr_ind_medios": len({p["medio"] for p in ind}),
            "pr_panel": len({p["panel"] for p in mias if p["en_titular"] and p["panel"]}),
            "pr_panel_sin_elpais": len({p["panel"] for p in ind if p["panel"]}),
            "pr_panel_medios": "|".join(sorted({p["panel"] for p in mias if p["en_titular"] and p["panel"]})),
            "pr_elpais": sum(1 for p in mias if p["en_titular"] and p["el_pais"]),
            "pr_elpais_antes": sum(1 for p in mias if p["en_titular"] and p["el_pais"] and p["antes_lista"]),
            "pr_listas_ajenas": len({(p["medio"], p["titular"]) for p in ajenas}),
            "pr_listas_fin_anio": len({(p["medio"], p["titular"]) for p in ajenas if p["fecha"] >= "2026-11-20"}),
        })
        r = resumen[-1]
        print("%2d %-38s dev=%-3d ventana=%-3d medios=%-3d titular=%-3d medios_tit=%-3d listas=%-2d crit=%d" % (
            pos, L["titulo"][:38], n_tot, n_vent, r["pr_medios"], n_tit, r["pr_medios_titular"], r["pr_listas"], r["pr_criticas_titular"]))
    piezas.sort(key=lambda p: (p["pos"], p["fecha"]))
    escribe_csv("03_prensa.csv", piezas)
    escribe_csv("03_prensa_resumen.csv", resumen)
    # listas y selecciones de otros medios: una fila por artículo, con los libros de los 50 que el buscador asocia a él
    arts = {}
    for p in piezas:
        if p["tipo_titular"] == "lista" and not p["el_pais"] and not p["sobre_babelia"]:
            a = arts.setdefault((p["medio"], p["titular"]), {"medio": p["medio"], "titular": p["titular"], "fecha": p["fecha"], "libros": set(), "enlace_google": p["enlace_google"]})
            a["libros"].add(p["pos"])
    filas = [{"medio": a["medio"], "titular": a["titular"], "fecha": a["fecha"], "n_libros": len(a["libros"]),
              "puestos_babelia": "|".join(str(x) for x in sorted(a["libros"])), "enlace_google": a["enlace_google"]} for a in arts.values()]
    filas.sort(key=lambda f: (-f["n_libros"], f["fecha"]))
    escribe_csv("03_prensa_listas.csv", filas)
    print("\nartículos de listas y selecciones de otros medios:", len(filas), "· con 3 o más de los 50:", sum(1 for f in filas if f["n_libros"] >= 3))


if __name__ == "__main__":
    main()
