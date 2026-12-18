"""Las noticias de cada vicepresidencia: lee sus fuentes (RSS o Atom), filtra lo que trata de IA y lo reciente, y
quita lo ya publicado en informes anteriores.

Cuando el resumen del feed es muy corto, intenta leer el artículo en su sitio original, solo si el robots.txt del
sitio lo permite. Lo que dicen las noticias se trata como dato, nunca como instrucción.
"""
import calendar
import hashlib
import re
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
from datetime import datetime, timedelta, timezone

from . import config
from .texto import parecido, sin_html, una_linea

PATRON_IA = re.compile(
    r"\b(AI|A\.I\.|IA|GenAI|LLMs?|GPT[-\s]?\d*\w*|ChatGPT|OpenAI|Anthropic|Claude|Gemini|Copilot|DeepSeek|Mistral|"
    r"Nvidia)\b"
    r"|inteligencia artificial|artificial intelligence|machine learning|aprendizaje autom[aá]tico|generative|"
    r"generativa|agentic|chatbot|large language model|modelo de lenguaje|agentes? de ia|ai agents?|automatizaci[oó]n "
    r"inteligente",
    re.I)
# «AI» e «IA» solo cuentan en mayúsculas, para no confundirlas con otras palabras
SIGLAS = re.compile(r"\b(AI|IA)\b")


def es_de_ia(texto):
    for coincidencia in PATRON_IA.finditer(texto or ""):
        palabra = coincidencia.group(0)
        if palabra.lower() in ("ai", "ia") and not SIGLAS.fullmatch(palabra):
            continue
        return True
    return False


def descargar(url, tiempo=config.TIEMPO_DE_DESCARGA):
    """(bytes, tipo de contenido). Se identifica como la mesa, con un enlace a su repositorio."""
    pedido = urllib.request.Request(url, headers={
        "User-Agent": config.AGENTE_WEB, "Accept-Language": "es-CO,es;q=0.9,en;q=0.8",
        "Accept": "application/rss+xml,application/atom+xml,application/xml,text/xml,text/html;q=0.9,*/*;q=0.5"})
    with urllib.request.urlopen(pedido, timeout=tiempo) as respuesta:
        datos = respuesta.read(config.MAX_BYTES_PAGINA + 1)
        if len(datos) > config.MAX_BYTES_PAGINA:
            raise ValueError("la respuesta es demasiado grande")
        return datos, respuesta.headers.get("Content-Type", "")


# ------------------------------------------------------------------ Feeds

def _fecha(entrada):
    for campo in ("published_parsed", "updated_parsed", "created_parsed"):
        valor = entrada.get(campo)
        if valor:
            return datetime.fromtimestamp(calendar.timegm(valor), tz=timezone.utc)
    return None


def _autores(entrada):
    nombres = []
    for autor in entrada.get("authors") or []:
        nombre = (autor.get("name") or "").strip() if isinstance(autor, dict) else ""
        if nombre:
            nombres.append(nombre)
    if not nombres and entrada.get("author"):
        nombres = [entrada.get("author")]
    separados = []
    for nombre in nombres:
        nombre = re.sub(r"^(by|por)\s+", "", sin_html(nombre), flags=re.I)
        nombre = re.sub(r"\([^)]*\)", "", nombre)           # «Ana Pérez (ana@medio.com)»
        for parte in re.split(r",\s*|\s+and\s+|\s+y\s+|\s*&\s*", nombre):
            parte = parte.strip(" .")
            if parte and "@" not in parte and len(parte) <= 60 and parte not in separados:
                separados.append(parte)
    return separados[:6]


def _resumen(entrada):
    candidatos = []
    for contenido in entrada.get("content") or []:
        candidatos.append(contenido.get("value") or "")
    candidatos += [entrada.get("summary") or "", entrada.get("description") or ""]
    textos = [sin_html(c) for c in candidatos if c]
    # El más largo suele ser el texto completo; se recorta para el modelo
    texto = max(textos, key=len) if textos else ""
    return texto[: config.MAX_CARACTERES_EXTRACTO]


def identificador(enlace):
    return hashlib.sha1(enlace.encode()).hexdigest()[:10]


def leer_feed(fuente, bajar=descargar):
    """Las entradas de un feed como diccionarios simples. Lanza una excepción si el feed no se pudo leer."""
    import feedparser
    datos, _ = bajar(fuente["url"])
    feed = feedparser.parse(datos)
    if feed.bozo and not feed.entries:
        raise ValueError(f"no es un feed válido ({type(feed.bozo_exception).__name__})")
    entradas = []
    for e in feed.entries:
        enlace = (e.get("link") or "").strip()
        titulo = una_linea(sin_html(e.get("title") or ""), 220)
        fecha = _fecha(e)
        if not enlace.startswith("http") or not titulo or not fecha:
            continue
        entradas.append({
            "id": identificador(enlace), "medio": fuente["medio"], "titulo": titulo, "enlace": enlace,
            "autores": _autores(e), "fecha": fecha, "texto": _resumen(e), "filtrar": fuente.get("filtrar", False),
            "idioma": fuente.get("idioma", "en")})
    return entradas


# ------------------------------------------------------------------ Selección de candidatas

def _ya_publicada(entrada, publicadas):
    if entrada["enlace"] in publicadas.get("enlaces", {}):
        return True
    return any(parecido(entrada["titulo"], t) >= config.UMBRAL_PARECIDO for t in publicadas.get("titulos", []))


def candidatas(vp, ahora, publicadas, bajar=descargar, vistas=None):
    """(candidatas de la vicepresidencia, registro de fuentes). `vistas` evita que dos vicepresidencias lleven la misma
    noticia el mismo día."""
    vistas = vistas if vistas is not None else []
    todas, registro = [], []
    for fuente in vp["fuentes"]:
        try:
            entradas = leer_feed(fuente, bajar)
            registro.append({"medio": fuente["medio"], "url": fuente["url"], "ok": True, "entradas": len(entradas)})
        except Exception as error:      # una fuente caída no detiene el informe
            registro.append({"medio": fuente["medio"], "url": fuente["url"], "ok": False,
                             "error": f"{type(error).__name__}: {str(error)[:120]}"})
            continue
        for e in entradas:
            if e["filtrar"] and not es_de_ia(f"{e['titulo']} {e['texto']}"):
                continue
            todas.append(e)

    def dentro(horas):
        limite = ahora - timedelta(hours=horas)
        elegidas = []
        for e in sorted(todas, key=lambda x: x["fecha"], reverse=True):
            if e["fecha"] < limite or e["fecha"] > ahora + timedelta(hours=2):
                continue
            if _ya_publicada(e, publicadas):
                continue
            if any(e["enlace"] == v["enlace"] or parecido(e["titulo"], v["titulo"]) >= config.UMBRAL_PARECIDO
                   for v in vistas + elegidas):
                continue
            elegidas.append(e)
            if len(elegidas) >= config.CANDIDATAS_POR_VP:
                break
        return elegidas

    elegidas = dentro(config.HORAS_DE_NOTICIAS)
    if len(elegidas) < config.NOTICIAS_POR_VP:
        elegidas = dentro(config.HORAS_AMPLIADAS)
    return elegidas, registro


# ------------------------------------------------------------------ Lectura del artículo

class Robots:
    """Respeta el robots.txt de cada sitio. Si el sitio no tiene uno, se puede leer; si no responde, no se lee."""

    def __init__(self, bajar=descargar):
        self.bajar, self.sitios = bajar, {}

    def permite(self, url):
        partes = urllib.parse.urlsplit(url)
        base = f"{partes.scheme}://{partes.netloc}"
        if base not in self.sitios:
            reglas = urllib.robotparser.RobotFileParser()
            try:
                datos, _ = self.bajar(base + "/robots.txt")
                reglas.parse(datos.decode("utf-8", errors="replace").splitlines())
            except urllib.error.HTTPError as error:
                if 400 <= error.code < 500:
                    reglas.allow_all = True
                else:
                    reglas.disallow_all = True
            except Exception:
                reglas.disallow_all = True
            self.sitios[base] = reglas
        return self.sitios[base].can_fetch("mesa-ejecutiva", url)


def completar_texto(entrada, robots, bajar=descargar):
    """Si el resumen del feed es corto, agrega el comienzo del artículo. Nunca falla: si no se puede leer, queda el
    resumen."""
    if len(entrada["texto"].split()) >= config.MIN_PALABRAS_RESUMEN:
        return entrada
    try:
        if not robots.permite(entrada["enlace"]):
            return entrada
        datos, tipo = bajar(entrada["enlace"])
        if "html" not in (tipo or "html").lower():
            return entrada
        import trafilatura
        texto = trafilatura.extract(datos.decode("utf-8", errors="replace"), include_comments=False,
                                    include_tables=False, favor_precision=True) or ""
        if len(texto.split()) > len(entrada["texto"].split()):
            entrada = {**entrada, "texto": re.sub(r"\s+", " ", texto)[: config.MAX_CARACTERES_EXTRACTO]}
    except Exception:
        pass
    return entrada
