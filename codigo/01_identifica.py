# -*- coding: utf-8 -*-
"""01 · Identifica la edición española de cada libro de la lista en Todostuslibros (CEGAL).

Entrada:  datos/00_lista_babelia.csv
Salida:   datos/01_ediciones.csv  (todas las ediciones candidatas, con la elegida marcada)

Todostuslibros da dos cifras de disponibilidad: la de la ficha del libro (`librerias_ficha`, la que la web rotula
«Disponible en N librerías» y la que se usa como indicador) y la de los listados de búsqueda (`librerias`, atributo
data-gtm-disponibilidad, siempre más baja). Se guardan las dos; su correlación de rangos es 0,97.
"""
import html, re, sys, urllib.parse
from _comun import Sesion, lee_csv, escribe_csv, norm, isbn13, texto_plano

S = Sesion("todostuslibros", pausa=1.2)
BUSCA = "https://www.todostuslibros.com/busquedas?keyword="


def candidatos(h):
    out = []
    for m in re.finditer(r'(?s)<li\s+class="book-col"(.*?)</li>', h):
        b = m.group(1)
        g = lambda k: html.unescape((re.search(r'data-gtm-%s="([^"]*)"' % k, b) or [None, ""])[1])
        au = re.search(r'(?s)<p class="author">(.*?)</p>', b)
        url = re.search(r'href="(https://www\.todostuslibros\.com/libros/[^"]+)"', b)
        op = re.search(r'(\d+)\s+opini', b)
        out.append({
            "titulo_ttl": g("titulo"), "isbn": g("isbn"), "precio": g("precio"),
            "editorial_ttl": g("editorial"), "librerias": g("disponibilidad"),
            "autor_ttl": re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", au.group(1)))).strip() if au else "",
            "url": url.group(1) if url else "", "opiniones_ttl": op.group(1) if op else "",
        })
    return out


def detalle(h):
    t = texto_plano(h)
    d = {}
    for campo, etiqueta in [("ean", "EAN:"), ("editorial_ficha", "Editorial:"), ("coleccion", "Colección:"),
                            ("fecha", "Fecha publicación :"), ("autoria", "Autoría:"), ("traduccion", "Traducción:"),
                            ("ilustracion", "Ilustración:"), ("paginas", "Nº páginas:"),
                            ("encuadernacion", "Encuadernación:"), ("idioma", "Idioma de publicación :"),
                            ("idioma_original", "Idioma original :"), ("pais", "País de publicación :")]:
        m = re.search(re.escape(etiqueta) + r"\s*\|\s*([^|]+)", t)
        d[campo] = m.group(1).strip() if m else ""
    m = re.search(r"Materia thema:\s*\|(.*?)(?:-->|Categorización)", t)
    d["thema"] = "; ".join(x.strip() for x in m.group(1).split("|") if x.strip()) if m else ""
    # categoría de primer nivel de la librería (migas de pan de la ficha)
    cats = re.findall(r'"@id":\s*"https://www\.todostuslibros\.com/categoria/[^"]+",\s*"name":\s*"([^"]+)"', h)
    d["categoria_ttl"] = html.unescape(cats[0]) if cats else ""
    d["subcategoria_ttl"] = html.unescape(cats[1]) if len(cats) > 1 else ""
    # librerías con el libro disponible: la cifra que la ficha rotula «Disponible en N librerías»
    m = re.search(r"var availableNum = (\d+)", h)
    d["librerias_ficha"] = m.group(1) if m else ""
    return d


def main():
    lista = lee_csv("00_lista_babelia.csv")
    filas = []
    for L in lista:
        pos = int(L["pos"])
        tn = norm(L["titulo"])
        # apellidos significativos del autor (palabras de 3 o más letras)
        apell = [w for w in norm(L["autor"]).split() if len(w) >= 3]
        vistos = {}
        consultas = [L["consulta"], L["titulo"]]
        for i, q in enumerate(consultas):
            meta, h = S.pide("b%02d_%d" % (pos, i), BUSCA + urllib.parse.quote_plus(q))
            for c in candidatos(h):
                c["consulta_url"] = meta["url"]; c["consulta_fecha"] = meta["fecha"]
                vistos.setdefault(c["isbn"], c)
        cand = []
        for c in vistos.values():
            tt = norm(re.sub(r"(?i)^(.*),\s*(el|la|los|las|un|una)$", r"\2 \1", c["titulo_ttl"].strip()))
            t_ok = tt == tn or tt.startswith(tn + " ") or tn.startswith(tt + " ") if tt else False
            au = norm(c["autor_ttl"])
            a_ok = sum(1 for w in apell if w in au.split()) >= min(2, len(apell)) if au else False
            if t_ok and a_ok:
                cand.append(c)
        for c in cand:
            meta, h = S.pide("d_" + isbn13(c["isbn"]), c["url"])
            c.update(detalle(h)); c["ficha_fecha"] = meta["fecha"]; c["ficha_http"] = meta["http"]
        # edición principal: en castellano, impresa, la más antigua de 2025-2026
        def clave(c):
            f = c.get("fecha", "")
            m = re.match(r"(\d\d)-(\d\d)-(\d{4})", f)
            iso = "%s-%s-%s" % (m.group(3), m.group(2), m.group(1)) if m else "9999"
            c["fecha_iso"] = iso if m else ""
            cast = 0 if norm(c.get("idioma", "")) in ("castellano", "espanol") else 1
            digital = 1 if re.search(r"(?i)digital|ebook|epub|audio", c.get("encuadernacion", "")) else 0
            reciente = 0 if iso[:4] in ("2025", "2026") else 1
            return (cast, digital, reciente, iso)
        cand.sort(key=clave)
        for j, c in enumerate(cand):
            c.update(pos=pos, titulo=L["titulo"], autor=L["autor"], principal=1 if j == 0 else 0)
            filas.append(c)
        if not cand:
            filas.append({"pos": pos, "titulo": L["titulo"], "autor": L["autor"], "principal": 0})
        e = cand[0] if cand else {}
        print("%2d  %-44s %-17s %-10s %-28s lib=%-4s cand=%d" % (
            pos, L["titulo"][:44], e.get("isbn", "— SIN IDENTIFICAR"), e.get("fecha", ""),
            e.get("editorial_ficha", "")[:28], e.get("librerias", ""), len(cand)))
    campos = ["pos", "titulo", "autor", "principal", "isbn", "ean", "titulo_ttl", "autor_ttl", "editorial_ttl",
              "editorial_ficha", "coleccion", "fecha", "fecha_iso", "autoria", "traduccion", "ilustracion", "paginas",
              "encuadernacion", "idioma", "idioma_original", "pais", "thema", "categoria_ttl", "subcategoria_ttl", "precio", "librerias_ficha", "librerias", "opiniones_ttl",
              "url", "consulta_url", "consulta_fecha", "ficha_fecha", "ficha_http"]
    escribe_csv("01_ediciones.csv", filas, campos)
    print("\nlibros con edición identificada:", len({f["pos"] for f in filas if f.get("principal") == 1}), "de", len(lista))


if __name__ == "__main__":
    main()
