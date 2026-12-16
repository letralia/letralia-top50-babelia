# -*- coding: utf-8 -*-
"""Letralia TOP50 Babelia · utilidades comunes.

Cada consulta a una fuente se guarda tal cual en crudo/<fuente>/ junto con un
fichero .meta.json (URL, fecha y hora, código HTTP). Los scripts posteriores
leen de esa caché, de modo que todo dato de la web se puede rastrear hasta la
respuesta original de la fuente.
"""
import csv, gzip, hashlib, http.cookiejar, json, os, re, sys, time, unicodedata
import urllib.error, urllib.parse, urllib.request
from datetime import datetime, timezone

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATOS = os.path.join(RAIZ, "datos")
CRUDO = os.path.join(RAIZ, "crudo")
WEB = os.path.join(RAIZ, "web")
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")
UA_API = "letralia-top50-babelia/0.1 (prototipo de investigacion)"


def ahora():
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def norm(s):
    """minúsculas, sin acentos ni signos; para comparar títulos y nombres"""
    s = unicodedata.normalize("NFKD", s or "")
    s = "".join(c for c in s if not unicodedata.combining(c)).lower()
    s = re.sub(r"[^a-z0-9]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def isbn13(s):
    d = re.sub(r"[^0-9Xx]", "", s or "")
    return d if len(d) == 13 else ""


def lee_csv(nombre):
    with open(os.path.join(DATOS, nombre), encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def escribe_csv(nombre, filas, campos=None):
    campos = campos or list(filas[0].keys())
    with open(os.path.join(DATOS, nombre), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=campos, extrasaction="ignore")
        w.writeheader()
        w.writerows(filas)


def lee_json(nombre, defecto=None):
    p = os.path.join(DATOS, nombre)
    if not os.path.exists(p):
        return defecto
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def escribe_json(nombre, obj):
    with open(os.path.join(DATOS, nombre), "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)


class Sesion:
    """Cliente HTTP con cookies y caché en disco."""

    def __init__(self, fuente, pausa=1.0, ua=UA, codif="utf-8"):
        self.fuente, self.pausa, self.codif = fuente, pausa, codif
        self.dir = os.path.join(CRUDO, fuente)
        os.makedirs(self.dir, exist_ok=True)
        self.cj = http.cookiejar.CookieJar()
        self.op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(self.cj))
        self.op.addheaders = [("User-Agent", ua), ("Accept-Language", "es-ES,es;q=0.9,en;q=0.6"),
                              ("Accept-Encoding", "gzip")]
        self._ultimo = 0.0

    def _ruta(self, clave):
        clave = re.sub(r"[^A-Za-z0-9_.-]+", "_", clave)[:120]
        return os.path.join(self.dir, clave)

    def en_cache(self, clave):
        r = self._ruta(clave)
        if os.path.exists(r + ".meta.json"):
            with open(r + ".meta.json", encoding="utf-8") as f:
                meta = json.load(f)
            cuerpo = ""
            if os.path.exists(r + ".txt"):
                with open(r + ".txt", encoding="utf-8") as f:
                    cuerpo = f.read()
            return meta, cuerpo
        return None

    def pide(self, clave, url, datos=None, cache=True, codif=None, guarda=True, reintentos=2):
        """Devuelve (meta, texto). meta: url, url_final, http, fecha, error."""
        if cache:
            c = self.en_cache(clave)
            if c and c[0].get("http") == 200:
                return c
        espera = self.pausa - (time.time() - self._ultimo)
        if espera > 0:
            time.sleep(espera)
        cuerpo, meta = "", {"fuente": self.fuente, "clave": clave, "url": url, "fecha": ahora()}
        if datos is not None:
            meta["post"] = {k: v for k, v in datos.items() if not k.startswith("_")}
        for intento in range(reintentos + 1):
            try:
                d = None
                if datos is not None:
                    d = urllib.parse.urlencode(datos, encoding=codif or self.codif).encode("ascii")
                r = self.op.open(url, d, timeout=60)
                raw = r.read()
                if r.headers.get("Content-Encoding") == "gzip":
                    raw = gzip.decompress(raw)
                cuerpo = raw.decode(codif or self.codif, "replace")
                meta.update(http=r.status, url_final=r.geturl(), bytes=len(raw))
                meta.pop("error", None)
                break
            except urllib.error.HTTPError as e:
                meta.update(http=e.code, error=str(e))
                if e.code in (403, 404, 410):
                    break
                if e.code == 429:   # la fuente pide ir más despacio: se espera lo que diga (o medio minuto)
                    try:
                        espera_429 = min(120, int(e.headers.get("Retry-After") or 30))
                    except Exception:
                        espera_429 = 30
                    time.sleep(espera_429)
            except Exception as e:  # red, tiempo de espera…
                meta.update(http=0, error=repr(e)[:200])
            time.sleep(2 + 3 * intento)
        self._ultimo = time.time()
        if guarda:
            r = self._ruta(clave)
            with open(r + ".meta.json", "w", encoding="utf-8") as f:
                json.dump(meta, f, ensure_ascii=False, indent=1)
            with open(r + ".txt", "w", encoding="utf-8") as f:
                f.write(cuerpo)
        return meta, cuerpo


def texto_plano(html, sep=" | "):
    t = re.sub(r"(?s)<script.*?</script>|<style.*?</style>|<!--.*?-->", " ", html)
    t = re.sub(r"<[^>]+>", "|", t)
    import html as _h
    t = _h.unescape(t)
    return re.sub(r"[\s|]{2,}", sep, t)
