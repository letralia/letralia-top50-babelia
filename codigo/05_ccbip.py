# -*- coding: utf-8 -*-
"""05 · CCBIP (Catálogo Colectivo de las Bibliotecas Públicas): registros y redes autonómicas que tienen el libro.

El OPAC no encuentra por ISBN en «cualquier campo», así que se busca por título y autor y se aceptan solo los
registros cuyo ISBN es el de la edición (o, si el registro no trae ISBN, cuyo título coincide y el año es 2025-2026).
No se recogen ejemplares ni préstamos (exigen entrar en el catálogo de cada red).
Entrada: datos/01_ediciones.csv · Salida: datos/05_ccbip.csv
"""
import re
from _comun import Sesion, lee_csv, escribe_csv, norm, isbn13, texto_plano

B = "https://catalogos.cultura.gob.es"
S = Sesion("ccbip", pausa=1.5, codif="latin-1")
BASE = {"ACC": "131", "START": "1", "FORM": "1", "xindbt": "", "xmismo": "on", "FORM_DIGITAL": "9", "xsface": "off"}


class Opac:
    def __init__(self):
        self.ses = None

    def abre(self):
        m, h = S.pide("_ini", B + "/CCBIP/cgi-ccbip/abnetopac?ACC=101", cache=False, guarda=False)
        self.ses = re.search(r"abnetopac/(O[^\"'?/]+)\?ACC=101", h).group(1)
        S.pide("_ini2", B + "/CCBIP/cgi-ccbip/abnetopac/" + self.ses + "?ACC=101", cache=False, guarda=False)
        self.nt = "NT1"

    def _sigue(self, h):
        m = re.search(r'<form action="/CCBIP/cgi-ccbip/abnetopac/(O[^"/]+)/(NT\d+)"[^>]*name="abnformSearch"', h)
        if m:
            self.ses, self.nt = m.group(1), m.group(2)

    def busca(self, clave, q):
        d = dict(BASE); d["xsqf01"] = q
        meta, h = S.pide(clave, B + "/CCBIP/cgi-ccbip/abnetopac/%s/%s" % (self.ses, self.nt), datos=d, cache=False)
        self._sigue(h)
        return meta, h

    def doc(self, clave, n):
        meta, h = S.pide(clave, B + "/CCBIP/cgi-ccbip/abnetopac/%s/%s?ACC=165&DOC=%d" % (self.ses, self.nt, n), cache=False)
        self._sigue(h)
        return meta, h


def registro(h):
    """ISBN, año, título y redes (código y TITN) de una página de documento."""
    t = texto_plano(h)
    isbns = set(isbn13(x) for x in re.findall(r"97[89][-0-9]{10,16}", t))
    redes = dict(re.findall(r"\b(BP[A-Z]{2,8})\s*---\s*(\d+)", t))
    m = re.search(r"Tipo de documento \| ([^|]+)\|", t)
    anio = re.search(r"\| Año \| (\d{4})", t)
    return {"isbns": isbns - {""}, "redes": redes, "titulo": m.group(1).strip(" /") if m else "", "anio": anio.group(1) if anio else ""}


def main():
    eds = [e for e in lee_csv("01_ediciones.csv") if e["principal"] == "1"]
    op = Opac(); op.abre()
    filas = []
    for i, L in enumerate(eds):
        pos, isbn = int(L["pos"]), isbn13(L["isbn"])
        ap = [w for w in norm(L["autor"]).split() if len(w) >= 4][-1:] or norm(L["autor"]).split()[-1:]
        q = "%s %s" % (norm(L["titulo"].split(":")[0]), ap[0])
        if i and i % 12 == 0:
            op.abre()   # sesión nueva de vez en cuando: el OPAC caduca
        meta, h = op.busca("b%02d" % pos, q)
        t = texto_plano(h)
        if "timeout" in h[:600].lower() or len(h) < 2000:
            op.abre(); meta, h = op.busca("b%02d" % pos, q); t = texto_plano(h)
        n = re.search(r"\((\d+) Registros?\)", t)
        regs = []
        if "NO recupera resultados" in t:
            pass
        elif n:   # lista de varios documentos: se abre cada uno (hasta 12)
            for k in range(1, min(int(n.group(1)), 12) + 1):
                m2, h2 = op.doc("b%02d_d%d" % (pos, k), k)
                regs.append(registro(h2))
        else:     # un solo documento, mostrado entero
            regs.append(registro(h))
        tn = norm(L["titulo"].split(":")[0])
        buenos = []
        for r in regs:
            if isbn in r["isbns"]:
                r["por"] = "isbn"; buenos.append(r)
            elif not r["isbns"] and norm(r["titulo"]).startswith(tn) and r["anio"] in ("2025", "2026"):
                r["por"] = "titulo_anio"; buenos.append(r)
        redes = sorted({c for r in buenos for c in r["redes"]})
        via = "no_encontrado" if not buenos else ("isbn" if all(r["por"] == "isbn" for r in buenos) else "titulo_anio")
        filas.append({"pos": pos, "titulo": L["titulo"], "isbn": isbn, "cc_via": via, "cc_candidatos": len(regs),
                      "cc_registros": len(buenos), "cc_redes": len(redes), "cc_codigos": "|".join(redes),
                      "cc_titn": "|".join("%s:%s" % (c, v) for r in buenos for c, v in sorted(r["redes"].items())),
                      "cc_consulta": q, "cc_consulta_url": B + "/CCBIP/cgi-ccbip/abnetopac?ACC=101", "cc_fecha": meta["fecha"], "cc_http": meta["http"]})
        f = filas[-1]
        print("%2d %-40s %-13s cand=%-2d reg=%-2d redes=%-2d %s" % (pos, L["titulo"][:40], via, len(regs), len(buenos), len(redes), f["cc_codigos"]))
    escribe_csv("05_ccbip.csv", filas)
    print("\ncon registro en CCBIP:", sum(1 for f in filas if f["cc_registros"]), "de", len(filas))


if __name__ == "__main__":
    main()
