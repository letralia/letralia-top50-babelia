# -*- coding: utf-8 -*-
"""05b · Bibliotecas públicas, red a red: ejemplares, bibliotecas y ejemplares prestados el día de la consulta.

El catálogo colectivo CCBIP va con retraso en los libros de 2026, así que se consulta el catálogo propio de cada red
autonómica que responde: siete con AbsysNet (Andalucía, Aragón, Asturias, Cantabria, Castilla y León, Comunidad de
Madrid y Navarra) y dos con Koha (Castilla-La Mancha y Galicia). Las demás redes no respondieron a una petición
normal el 13-12-2026 (o usan otro programa) y quedan fuera: el dato es un mínimo. El catálogo de Castilla-La Mancha
dice si hay registro, pero carga los ejemplares con una aplicación aparte: de esa red solo se anota el registro.

Enlace con el libro: los dos programas se consultan por ISBN (AbsysNet lo exige con guiones). Si AbsysNet no devuelve
nada, se repite por título, autor y año, y solo se aceptan los registros cuyo ISBN es el de la edición. Solo cuenta
la edición española identificada (no otras lenguas ni formatos).
Uso: python 05b_redes_publicas.py [CÓDIGO_DE_RED ...]   (sin argumentos, todas, una tras otra)
Salida: datos/05b_redes_<CÓDIGO>.csv por red; 10_indicadores.py las reúne.
"""
import re, sys, urllib.parse
from _comun import Sesion, lee_csv, escribe_csv, norm, isbn13, texto_plano

REDES = {
    "BPAND": ("Andalucía", "absys", "https://www.juntadeandalucia.es/cultura/absys/abnopac/abnetcl.cgi"),
    "BPARA": ("Aragón", "absys", "https://bibliotecas.aragon.es/cgi-bin/opac"),
    "BPAST": ("Asturias", "absys", "https://absys.asturias.es/cgi-bin/opacbp"),
    "BPCAN": ("Cantabria", "absys", "http://slpc.cantabria.es/cgi-bin/abnetopac2"),
    "BPCYL": ("Castilla y León", "absys", "http://rabel.jcyl.es/cgi-bin/abnetopac"),
    "BPCMA": ("Comunidad de Madrid", "absys", "https://gestiona3.madrid.org/biblio_publicas/cgi-bin/abnetopac"),
    "BPNAV": ("Navarra", "absys", "http://www.navarra.es/Appsext/opac/abnetcl.exe"),
    "BPCLM": ("Castilla-La Mancha", "koha", "https://reddebibliotecas.jccm.es/cgi-bin/koha/"),
    "BPGAL": ("Galicia", "koha", "http://catalogo-rbgalicia.xunta.gal/cgi-bin/koha/"),
}
PRESTADO = re.compile(r"(?i)despu[eé]s de|prestad|devoluci|vence|en pr[eé]stamo|checked")


class Absys:
    def __init__(self, cod, base):
        self.cod, self.base = cod, base
        self.S = Sesion("redes_" + cod, pausa=1.2, codif="latin-1")
        self.accion, self.campos = None, None

    def abre(self):
        m, h = self.S.pide("_ini", self.base + "?ACC=101", cache=False, guarda=False)
        r = re.search(r'URL=([^"]+)"', h)
        if r:
            m, h = self.S.pide("_ini2", urllib.parse.urljoin(m.get("url_final", self.base), r.group(1)), cache=False, guarda=False)
        self._form(h, m)

    def _form(self, h, m):
        f = re.search(r'(?s)<form action="([^"]+)"[^>]*name="abnformSearch".*?</form>', h)
        if f:
            self.accion = urllib.parse.urljoin(m.get("url_final", self.base), f.group(1))
            self.campos = dict(re.findall(r'<input type="hidden" name="([^"]+)" value="([^"]*)"', f.group(0)))
            return True
        return False

    def busca(self, clave, q):
        c = self.S.en_cache(clave)
        if c and c[0].get("http") == 200 and len(c[1]) > 2000:
            return c
        for intento in (1, 2):
            if not self.accion:
                self.abre()
            d = dict(self.campos or {}); d["xsqf01"] = q
            m, h = self.S.pide(clave, self.accion, datos=d, cache=False)
            if self._form(h, m):
                return m, h
            self.accion = None   # sesión caducada: se abre otra y se repite una vez
        return m, h

    def doc(self, clave, k):
        c = self.S.en_cache(clave)
        if c and c[0].get("http") == 200 and len(c[1]) > 2000:
            return c
        if not self.accion:
            self.abre()
        u = re.sub(r"/NT\d+$", lambda x: x.group(0), self.accion) + "?ACC=165&DOC=%d" % k
        m, h = self.S.pide(clave, u, cache=False)
        self._form(h, m)
        return m, h


def copias_absys(h):
    filas = re.findall(r'<tr data-disp="([^"]*)"', h)
    suc = set(re.findall(r'class="sucosu">([^<]+)<', h))
    # cada ejemplar está dentro de la tabla de su sucursal; si no hay códigos, se cuentan los títulos de acordeón
    if not suc:
        suc = set(re.findall(r'id="copias_accordionBtn_([^"]+)"', h))
    return {"ejemplares": len(filas), "prestados": sum(1 for x in filas if PRESTADO.search(x)),
            "bibliotecas": len(suc), "estados": filas, "_bib": suc}


def registro_absys(h):
    t = texto_plano(h)
    isbns = {isbn13(x) for x in re.findall(r"97[89][-0-9 ]{10,17}", t)} - {""}
    m = re.search(r"Tipo de documento \| ([^|]+)\|", t)
    anio = re.search(r"\| Año \| \D{0,3}(\d{4})", t) or re.search(r"\b(202[456])\b", t)
    return {"isbns": isbns, "titulo": m.group(1).strip(" /") if m else "", "anio": anio.group(1) if anio else "", **copias_absys(h)}


def consulta_absys(op, L, pos, isbn, anio):
    """Primero por ISBN con guiones (el catálogo no lo encuentra sin ellos); si no devuelve nada, por título (con sus
    tildes y eñes: sin ellas el catálogo no encuentra «preñados» ni «otoño»), autor y año. Se aceptan solo los
    registros cuyo ISBN es el de la edición."""
    ap = [w for w in norm(L["autor"]).split() if len(w) >= 4][-1:] or norm(L["autor"]).split()[-1:]
    titulo = re.sub(r"[^\w\s]", " ", L["titulo"].split(":")[0].lower())
    titulo = re.sub(r"\s+", " ", titulo).strip()
    consultas = [("i%02d" % pos, L["isbn"]), ("t%02d_0" % pos, "%s %s %s" % (titulo, ap[0], anio)), ("t%02d_1" % pos, "%s %s" % (titulo, ap[0]))]
    regs, meta, via = [], None, ""
    for clave, q in consultas:
        meta, h = op.busca(clave, q)
        t = texto_plano(h)
        n = re.search(r"\((\d+) Registros?\)", t)
        regs = []
        if n:
            for k in range(1, min(int(n.group(1)), 15) + 1):
                m2, h2 = op.doc("%s_d%d" % (clave, k), k)
                regs.append(registro_absys(h2))
        elif "Tipo de documento" in t or "data-disp=" in h:
            regs.append(registro_absys(h))
        if any(isbn in r["isbns"] for r in regs):
            via = "isbn" if clave.startswith("i") else "titulo_e_isbn"
            break
    buenos = [r for r in regs if isbn in r["isbns"]]
    return buenos, len(regs), meta


def consulta_koha(S, base, L, pos, isbn):
    m, h = S.pide("b%02d" % pos, base + "opac-search.pl?q=" + isbn)
    ids = []
    if "opac-detail.pl" in m.get("url_final", ""):
        ids = [re.search(r"biblionumber=(\d+)", m["url_final"]).group(1)]
    else:
        for x in re.findall(r"opac-detail\.pl\?biblionumber=(\d+)", h):
            if x not in ids:
                ids.append(x)
    regs = []
    for b in ids[:8]:
        m2, h2 = S.pide("b%02d_d%s" % (pos, b), base + "opac-detail.pl?biblionumber=%s&viewallitems=1" % b)
        t = texto_plano(h2)
        if isbn not in {isbn13(x) for x in re.findall(r"97[89][-0-9 ]{10,17}", t)}:
            continue
        filas = re.findall(r'(?s)<tr[^>]*typeof="Offer">(.*?)</tr>', h2)
        est = [(re.search(r'class="item-status ([^"]*)"', f) or [0, "otro"])[1] for f in filas]
        bib = {re.sub(r"\s+", " ", (re.search(r'(?s)<td class="location"[^>]*>.*?<span>([^<]+)</span>', f) or [0, ""])[1]).strip() for f in filas} - {""}
        regs.append({"ejemplares": len(filas), "prestados": sum(1 for e in est if "checkedout" in e), "bibliotecas": len(bib), "estados": est, "_bib": bib})
    return regs, len(ids), m


def red(cod):
    nombre, tipo, base = REDES[cod]
    eds = [e for e in lee_csv("01_ediciones.csv") if e["principal"] == "1"]
    filas = []
    op = Absys(cod, base) if tipo == "absys" else None
    S = Sesion("redes_" + cod, pausa=1.2) if tipo == "koha" else None
    for i, L in enumerate(eds):
        pos, isbn = int(L["pos"]), isbn13(L["isbn"])
        anio = (L.get("fecha_iso") or "2026")[:4]
        try:
            if tipo == "absys":
                buenos, cand, meta = consulta_absys(op, L, pos, isbn, anio)
            else:
                buenos, cand, meta = consulta_koha(S, base, L, pos, isbn)
            ok = meta and meta.get("http") == 200
        except Exception as e:
            buenos, cand, meta, ok = [], 0, {"fecha": "", "http": 0, "error": repr(e)[:120]}, False
        f = {"pos": pos, "titulo": L["titulo"], "isbn": isbn, "red": cod, "red_nombre": nombre,
             "via": "isbn" if buenos else ("no_encontrado" if ok else "error"), "candidatos": cand, "registros": len(buenos),
             "ejemplares": sum(r["ejemplares"] for r in buenos) if buenos else "",
             "prestados": sum(r["prestados"] for r in buenos) if buenos else "",
             "bibliotecas": len(set().union(*[r["_bib"] for r in buenos])) if buenos else "",
             "fecha": meta.get("fecha", ""), "http": meta.get("http", "")}
        filas.append(f)
        print("%s %2d %-34s %-13s cand=%-2s reg=%s ej=%-4s prest=%-4s bib=%s" % (cod, pos, L["titulo"][:34], f["via"], cand, f["registros"], f["ejemplares"], f["prestados"], f["bibliotecas"]), flush=True)
    escribe_csv("05b_redes_%s.csv" % cod, filas)
    print("%s: con registro %d de %d" % (cod, sum(1 for f in filas if f["registros"]), len(filas)), flush=True)


if __name__ == "__main__":
    for cod in (sys.argv[1:] or list(REDES)):
        red(cod)
