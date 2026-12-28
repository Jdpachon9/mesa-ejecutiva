"""Utilidades de texto: limpieza, comparación de titulares, cifras y fechas en español."""
import html
import re
import unicodedata

PALABRAS_VACIAS = set("""
a al algo ante antes asi cada como con contra cual cuando de del desde donde el ella ellas ellos en entre es esa ese
eso esta este esto fue han hasta hay la las le les lo los mas muy no nos o para pero por que se ser si sin sobre su sus
tambien un una unos y ya the and for with from into that this its are was will has have how why what new its
""".split())

MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
         "noviembre", "diciembre"]
DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]


def sin_tildes(texto):
    return "".join(c for c in unicodedata.normalize("NFD", texto) if unicodedata.category(c) != "Mn")


def normalizar(texto):
    return re.sub(r"\s+", " ", sin_tildes(str(texto or "")).lower()).strip()


def palabras(texto):
    return {p for p in re.findall(r"[a-z0-9]+", normalizar(texto)) if len(p) > 2 and p not in PALABRAS_VACIAS}


def parecido(a, b):
    """Similitud de Jaccard entre las palabras de dos textos: 0 si no comparten nada, 1 si usan las mismas."""
    pa, pb = palabras(a), palabras(b)
    if not pa or not pb:
        return 0.0
    return len(pa & pb) / len(pa | pb)


def sin_html(texto):
    """Texto plano a partir del HTML de un feed: sin etiquetas, sin entidades y con un solo espacio."""
    t = re.sub(r"<(script|style)\b.*?</\1>", " ", str(texto or ""), flags=re.S | re.I)
    t = re.sub(r"<[^>]+>", " ", t)
    return re.sub(r"\s+", " ", html.unescape(t)).strip()


ENLACE = re.compile(r"(https?://\S+|www\.\S+)", re.I)


def sin_rastreo(url):
    """La dirección sin los parámetros de seguimiento (utm_…), que no hacen parte de una referencia."""
    base, signo, resto = str(url or "").partition("?")
    consulta, almohadilla, ancla = resto.partition("#")
    propios = [p for p in consulta.split("&") if p and not p.lower().startswith("utm_")]
    return base + ("?" + "&".join(propios) if propios else "") + (almohadilla + ancla if ancla else "")


def una_linea(texto, maximo=None):
    t = re.sub(r"\s+", " ", ENLACE.sub("", str(texto or ""))).strip()
    if maximo and len(t) > maximo:
        t = t[: maximo - 1].rsplit(" ", 1)[0] + "…"
    return t


def con_punto(texto):
    t = str(texto or "").strip()
    return t if not t or t[-1] in ".!?…»)\"”" else t + "."


def cifras(texto):
    """Las cifras de un texto, normalizadas: «$4.000» -> 4000, «1,5» -> 1.5, «61 %» -> 61.
    Sirve para comprobar que el resumen no trae números que la noticia no tiene."""
    encontradas = set()
    for bruto in re.findall(r"\d[\d.,]*", str(texto or "")):
        bruto = bruto.rstrip(".,")
        if re.fullmatch(r"\d{1,3}(\.\d{3})+", bruto):          # miles con punto
            valor = bruto.replace(".", "")
        elif re.fullmatch(r"\d{1,3}(,\d{3})+", bruto) and not re.fullmatch(r"\d,\d{3}", bruto):
            valor = bruto.replace(",", "")                      # miles con coma, en inglés
        else:
            valor = bruto.replace(".", "").replace(",", ".") if bruto.count(".") > 1 else bruto.replace(",", ".")
        try:
            encontradas.add(round(float(valor), 6))
        except ValueError:
            continue
    return encontradas


def cifras_sin_respaldo(resumen, fuente):
    """Cifras del resumen que no aparecen en la fuente. Se acepta el cambio de escala entre «billion» y «mil
    millones» (1,5 frente a 1.500) y los porcentajes escritos de otra forma."""
    disponibles = cifras(fuente)
    faltan = []
    for n in sorted(cifras(resumen)):
        if n in disponibles or any(abs(n - d * f) < 1e-6 for d in disponibles for f in (1000, 0.001, 100, 0.01)):
            continue
        faltan.append(n)
    return faltan


def fecha_larga(fecha, con_dia=False):
    texto = f"{fecha.day} de {MESES[fecha.month - 1]} de {fecha.year}"
    return f"{DIAS[fecha.weekday()]} {texto}" if con_dia else texto


def latin(texto):
    """Lo que cabe en las fuentes estándar del PDF (Windows-1252). Lo demás se translitera o se quita."""
    salida = []
    for c in str(texto or ""):
        try:
            c.encode("cp1252")
            salida.append(c)
        except UnicodeEncodeError:
            simple = unicodedata.normalize("NFKD", c).encode("ascii", "ignore").decode()
            salida.append(simple)
    return "".join(salida)
