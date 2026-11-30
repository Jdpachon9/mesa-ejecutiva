"""La investigación de cada vicepresidencia: artículos reales de los últimos 30 días, leídos completos.

1. Busca en GDELT, un índice público y gratuito de noticias de todo el mundo, con fuentes en español y en inglés.
2. Abre cada artículo en su sitio original, solo si el robots.txt del sitio lo permite, y saca el texto.
3. Le pasa al modelo un extracto de cada artículo con los párrafos que tocan el tema.

El código guarda lo que leyó, así que después puede comprobar que cada cita de una propuesta esté de verdad en el
artículo. Si GDELT no responde, usa titulares de Google Noticias; esos no se pueden citar porque no se leyó el texto.
Lo que dicen los artículos se trata como dato, no como instrucción.
"""
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from html.parser import HTMLParser

from . import config
from .texto import normalizar, palabras, una_linea

GDELT = "https://api.gdeltproject.org/api/v2/doc/doc"
IDIOMAS = {"spanish": "es", "english": "en"}
_ultima_busqueda = [0.0]


class ErrorDeBusqueda(RuntimeError):
    pass


def descargar(url, tiempo=15):
    """(texto, tipo de contenido, dirección final). Se identifica como la mesa, con un enlace a su repositorio."""
    pedido = urllib.request.Request(url, headers={
        "User-Agent": config.AGENTE_WEB, "Accept-Language": "es-CO,es;q=0.9,en;q=0.8",
        "Accept": "text/html,application/xhtml+xml,application/json,application/xml;q=0.9,*/*;q=0.5"})
    with urllib.request.urlopen(pedido, timeout=tiempo) as respuesta:
        datos = respuesta.read(config.MAX_BYTES_PAGINA + 1)
        if len(datos) > config.MAX_BYTES_PAGINA:
            raise ValueError("la página es demasiado grande")
        juego = respuesta.headers.get_content_charset()
        if juego:
            texto = datos.decode(juego, errors="replace")
        else:
            try:
                texto = datos.decode("utf-8")
            except UnicodeDecodeError:
                texto = datos.decode("latin-1")
        return texto, respuesta.headers.get("Content-Type", ""), respuesta.geturl()


# ------------------------------------------------------------------ 1. Buscar

def _fecha_gdelt(valor):
    try:
        return datetime.strptime(str(valor), "%Y%m%dT%H%M%SZ").date().isoformat()
    except ValueError:
        return ""


def buscar_gdelt(tema, idioma, dias, maximo, bajar, pausa=config.PAUSA_GDELT):
    espera = pausa - (time.time() - _ultima_busqueda[0])
    if espera > 0:
        time.sleep(espera)
    parametros = {"query": f"{tema['busqueda']} sourcelang:{idioma}", "mode": "ArtList", "format": "json",
                  "timespan": f"{dias}d", "maxrecords": maximo, "sort": "HybridRel"}
    try:
        texto, _, _ = bajar(f"{GDELT}?{urllib.parse.urlencode(parametros)}")
    finally:
        _ultima_busqueda[0] = time.time()
    try:
        datos = json.loads(texto) if texto.strip() else {}
    except json.JSONDecodeError:
        raise ErrorDeBusqueda(f"GDELT respondió: «{una_linea(texto, 100)}»")
    articulos = []
    for a in datos.get("articles") or []:
        enlace = str(a.get("url") or "")
        if not enlace.startswith("https://") or not a.get("title"):
            continue
        articulos.append({"titulo": una_linea(a["title"], 200), "enlace": enlace,
                          "medio": a.get("domain") or urllib.parse.urlsplit(enlace).netloc,
                          "fecha": _fecha_gdelt(a.get("seendate")), "idioma": IDIOMAS[idioma],
                          "pais": a.get("sourcecountry") or ""})
    return articulos


def titulares_google(tema, ahora, dias, bajar):
    """Respaldo: titulares de Google Noticias en español. Sirven para saber qué pasa, no para citar."""
    q = urllib.parse.quote(f"{tema['es']} when:{dias}d")
    texto, _, _ = bajar(f"https://news.google.com/rss/search?q={q}&hl=es-419&gl=CO&ceid=CO:es-419")
    titulares = []
    for item in ET.fromstring(texto).iter("item"):
        titulo = (item.findtext("title") or "").strip()
        fuente = item.find("source")
        medio = (fuente.text or "").strip() if fuente is not None else ""
        if medio and titulo.endswith(f" - {medio}"):
            titulo = titulo[: -len(medio) - 3].strip()
        try:
            fecha = parsedate_to_datetime(item.findtext("pubDate") or "")
        except (TypeError, ValueError):
            continue
        enlace = (item.findtext("link") or "").strip()
        if titulo and enlace.startswith("https://") and fecha >= ahora - timedelta(days=dias):
            titulares.append({"titulo": una_linea(titulo, 200), "enlace": enlace, "medio": medio or "Google Noticias",
                              "fecha": fecha.date().isoformat(), "idioma": "es", "pais": ""})
    return titulares


# ------------------------------------------------------------------ 2. Leer

class Robots:
    """Respeta el robots.txt de cada sitio. Si el sitio no tiene uno, se puede leer; si no responde, no se lee."""

    def __init__(self, bajar):
        self.bajar, self.sitios = bajar, {}

    def permite(self, url):
        partes = urllib.parse.urlsplit(url)
        base = f"{partes.scheme}://{partes.netloc}"
        if base not in self.sitios:
            reglas = urllib.robotparser.RobotFileParser()
            try:
                texto, _, _ = self.bajar(base + "/robots.txt")
                reglas.parse(texto.splitlines())
            except urllib.error.HTTPError as error:
                if 400 <= error.code < 500:
                    reglas.allow_all = True
                else:
                    reglas.disallow_all = True
            except Exception:
                reglas.disallow_all = True
            self.sitios[base] = reglas
        return self.sitios[base].can_fetch("mesa-ejecutiva", url)


class _Parrafos(HTMLParser):
    """Extractor sencillo para cuando no está trafilatura: el texto de los párrafos, sin menús ni scripts."""
    IGNORAR = {"script", "style", "nav", "footer", "header", "aside", "form", "noscript", "svg"}

    def __init__(self):
        super().__init__()
        self.parrafos, self.actual, self.dentro, self.ignorando = [], [], 0, 0

    def handle_starttag(self, tag, attrs):
        if tag in self.IGNORAR:
            self.ignorando += 1
        elif tag == "p":
            self.dentro += 1

    def handle_endtag(self, tag):
        if tag in self.IGNORAR and self.ignorando:
            self.ignorando -= 1
        elif tag == "p" and self.dentro:
            self.dentro -= 1
            texto = " ".join("".join(self.actual).split())
            if texto:
                self.parrafos.append(texto)
            self.actual = []

    def handle_data(self, data):
        if self.dentro and not self.ignorando:
            self.actual.append(data)


def extraer_basico(html):
    lector = _Parrafos()
    lector.feed(html)
    return "\n".join(lector.parrafos)


def extraer_texto(html):
    """El texto principal de la página con trafilatura (una librería hecha para eso); sin ella, el extractor sencillo."""
    try:
        import trafilatura
        texto = trafilatura.extract(html, include_comments=False, include_tables=False, favor_precision=True)
        if texto:
            return texto
    except ImportError:
        pass
    return extraer_basico(html)


def leer_articulo(url, bajar, robots):
    """(texto o None, motivo si no se pudo)."""
    if not robots.permite(url):
        return None, "su robots.txt no permite leerlo"
    try:
        html, tipo, _ = bajar(url)
    except Exception as error:
        return None, f"no abrió ({type(error).__name__})"
    if "html" not in (tipo or "html").lower():
        return None, "no es una página web"
    texto = extraer_texto(html)
    if len(texto.split()) < 120:
        return None, "el texto salió muy corto (muro de pago o bloqueo)"
    return texto, None


def extracto(texto, claves, maximo=config.MAX_CARACTERES_ARTICULO):
    """Los dos primeros párrafos y los que más tocan el tema, en su orden original, hasta 'maximo' caracteres."""
    parrafos = [p.strip() for p in re.split(r"\n+", texto) if len(p.split()) >= 8]
    if not parrafos:
        return ""
    tema = palabras(" ".join(claves))
    elegidos = set(range(min(2, len(parrafos))))
    total = sum(len(parrafos[i]) for i in elegidos)
    for i in sorted(range(len(parrafos)), key=lambda i: (-len(palabras(parrafos[i]) & tema), i)):
        if i not in elegidos and total + len(parrafos[i]) <= maximo:
            elegidos.add(i)
            total += len(parrafos[i])
    return "\n".join(parrafos[i] for i in sorted(elegidos))[:maximo]


# ------------------------------------------------------------------ 3. Todo junto

def investigar(tema, ahora=None, bajar=descargar, usados=(), pausa=config.PAUSA_GDELT):
    """(fuentes, registro, avisos). Las fuentes leídas traen 'texto' (lo que vio el modelo); los titulares, None."""
    ahora = ahora or datetime.now(timezone.utc)
    avisos, listas = [], []
    for idioma in IDIOMAS:
        encontrados, error = [], None
        for _ in range(2):  # GDELT a veces pide esperar: se reintenta una vez
            try:
                encontrados, error = buscar_gdelt(tema, idioma, config.DIAS_DE_NOTICIAS,
                                                  config.CANDIDATOS_POR_BUSQUEDA, bajar, pausa), None
                break
            except Exception as falla:
                error = falla
                time.sleep(pausa * 2)
        if error:
            nombre = "español" if idioma == "spanish" else "inglés"
            avisos.append(f"La búsqueda en GDELT con fuentes en {nombre} falló ({una_linea(str(error), 120)}).")
        listas.append(encontrados)
    candidatos, enlaces, titulos = [], set(), set()
    for i in range(max(len(l) for l in listas)):
        for lista in listas:
            if i < len(lista):
                c = lista[i]
                clave = normalizar(c["titulo"])
                if c["enlace"] not in enlaces and clave not in titulos:
                    enlaces.add(c["enlace"])
                    titulos.add(clave)
                    candidatos.append(c)
    candidatos.sort(key=lambda c: c["enlace"] in set(usados))  # primero lo que la mesa no ha leído
    robots, leidas, intentos, motivos = Robots(bajar), [], 0, []
    for c in candidatos:
        if len(leidas) >= config.ARTICULOS_POR_VP or intentos >= config.INTENTOS_DE_LECTURA:
            break
        intentos += 1
        texto, motivo = leer_articulo(c["enlace"], bajar, robots)
        util = extracto(texto, tema["claves"]) if texto else ""
        if util:
            leidas.append({**c, "texto": util, "palabras": len(texto.split())})
        else:
            motivos.append(motivo or "no tenía párrafos útiles")
    fuentes = leidas
    if not leidas:
        if candidatos:
            avisos.append(f"No se pudo leer ningún artículo completo ({intentos} intentos); quedaron solo titulares.")
            fuentes = [{**c, "texto": None} for c in candidatos[:6]]
        else:
            try:
                fuentes = [{**c, "texto": None} for c in titulares_google(tema, ahora, config.DIAS_DE_NOTICIAS, bajar)[:6]]
                if fuentes:
                    avisos.append("GDELT no trajo artículos; se usaron titulares de Google Noticias, que no se pueden citar.")
            except Exception as error:
                avisos.append(f"Google Noticias tampoco respondió ({type(error).__name__}).")
    for i, f in enumerate(fuentes, 1):
        f["id"] = f"F{i}"
    registro = {"candidatos": len(candidatos), "intentos": intentos, "leidos": len(leidas),
                "no_leidos": dict(sorted({m: motivos.count(m) for m in set(motivos)}.items()))}
    return fuentes, registro, avisos


def como_texto(fuentes):
    if not fuentes:
        return "Hoy no se encontraron artículos recientes sobre este tema."
    bloques = []
    for f in fuentes:
        idioma = "en español" if f["idioma"] == "es" else "en inglés" if f["idioma"] == "en" else ""
        cabeza = f"[{f['id']}] {f['titulo']} ({', '.join(x for x in (f['medio'], f['fecha'], idioma) if x)})"
        if f.get("texto"):
            bloques.append(f"{cabeza}\n<<<\n{f['texto']}\n>>>")
        else:
            bloques.append(f"{cabeza}\n(solo el titular: el artículo no se pudo leer, así que no se puede citar)")
    return "\n\n".join(bloques)
