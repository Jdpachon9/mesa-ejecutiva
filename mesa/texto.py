"""Utilidades de texto: normalizar, comparar ideas, sacar cifras, fechas en español y formato de números."""
import re
import unicodedata

PALABRAS_VACIAS = set("""
a al algo algun alguna algunas alguno algunos ante antes aqui asi aun cada como con contra cual cuales cuando de del
desde donde dos el ella ellas ellos en entre era es esa esas ese eso esos esta estan estas este esto estos fue han hasta
hay la las le les lo los mas me mi muy nada ni no nos o otra otras otro otros para pero poco por porque que quien se
ser si sin sobre su sus tambien tan tanto te tiene tienen todo todos tu un una unas uno unos usar ya y
pricex producto productos usuario usuarios persona personas hacer puede pueden mejor mejorar nuevo nueva
proyecto chat minero mineros mineria oro mineral minerales
""".split())


def de(nombre):
    """«de PriceX», «del chat del proyecto»: la preposición con su contracción."""
    nombre = str(nombre or "")
    return "del " + nombre[3:] if nombre.lower().startswith("el ") else "de " + nombre


def a(nombre):
    """«a PriceX», «al chat del proyecto»."""
    nombre = str(nombre or "")
    return "al " + nombre[3:] if nombre.lower().startswith("el ") else "a " + nombre


def mayuscula(texto):
    texto = str(texto or "")
    return texto[:1].upper() + texto[1:]


def sin_tildes(texto):
    return "".join(c for c in unicodedata.normalize("NFD", texto) if unicodedata.category(c) != "Mn")


def normalizar(texto):
    return re.sub(r"\s+", " ", sin_tildes(str(texto or "")).lower()).strip()


def comparable(texto):
    """Para comprobar citas: minúsculas, sin tildes, sin signos de puntuación y con un solo espacio entre palabras.
    Las palabras y su orden tienen que ser los mismos; la puntuación y las comillas no importan."""
    t = unicodedata.normalize("NFKC", str(texto or ""))
    return " ".join(re.sub(r"[^\w\s]", " ", normalizar(t)).split())


def raiz(palabra):
    """Una raíz muy simple para que «alertas» y «alerta» cuenten igual."""
    for final in ("ciones", "cion", "es", "s"):
        if len(palabra) > len(final) + 3 and palabra.endswith(final):
            return palabra[: -len(final)]
    return palabra


def palabras(texto):
    return {raiz(p) for p in re.findall(r"[a-z0-9ñ]+", normalizar(texto)) if len(p) > 2 and p not in PALABRAS_VACIAS}


def parecido(a, b):
    """Similitud de Jaccard entre las palabras de dos textos: 0 si no comparten nada, 1 si usan las mismas."""
    pa, pb = palabras(a), palabras(b)
    if not pa or not pb:
        return 0.0
    return len(pa & pb) / len(pa | pb)


ENLACE = re.compile(r"(https?://\S+|www\.\S+)", re.I)


def sin_enlaces(texto):
    """Los enlaces solo salen de la lista de fuentes; si el modelo escribe uno, se quita."""
    return re.sub(r"\s{2,}", " ", ENLACE.sub("", str(texto or ""))).strip()


def una_linea(texto, maximo=None):
    t = re.sub(r"\s+", " ", sin_enlaces(texto)).strip()
    if maximo and len(t) > maximo:
        t = t[: maximo - 1].rsplit(" ", 1)[0] + "…"
    return t


def con_punto(texto):
    """Cierra la frase con punto si el modelo no lo puso."""
    t = str(texto or "").strip()
    return t if not t or t[-1] in ".!?…»)" else t + "."


def cifras(texto):
    """Las cifras de un texto, normalizadas: «$4.000» -> 4000, «0,0012» -> 0.0012, «61 %» -> 61."""
    encontradas = set()
    for bruto in re.findall(r"\d[\d.,]*", str(texto or "")):
        bruto = bruto.rstrip(".,")
        if re.fullmatch(r"\d{1,3}(\.\d{3})+", bruto):          # miles con punto
            valor = bruto.replace(".", "")
        elif re.fullmatch(r"\d{1,3}(,\d{3})+", bruto) and not re.fullmatch(r"\d,\d{3}", bruto):
            valor = bruto.replace(",", "")                      # miles con coma (en inglés)
        else:
            valor = bruto.replace(".", "").replace(",", ".") if bruto.count(".") > 1 else bruto.replace(",", ".")
        try:
            numero = float(valor)
        except ValueError:
            continue
        encontradas.add(round(numero, 6))
    return encontradas


MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
         "noviembre", "diciembre"]
DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]


def fecha_larga(fecha, con_dia=False):
    texto = f"{fecha.day} de {MESES[fecha.month - 1]} de {fecha.year}"
    return f"{DIAS[fecha.weekday()]} {texto}" if con_dia else texto


def fecha_corta(fecha):
    return f"{fecha.day} {MESES[fecha.month - 1][:3]}"


def hora(momento):
    h = momento.hour % 12 or 12
    sufijo = "a.\u00a0m." if momento.hour < 12 else "p.\u00a0m."
    return f"{h}:{momento.minute:02d}\u00a0{sufijo}"


def numero(valor, decimales=0):
    """Formato colombiano: punto de miles y coma decimal."""
    texto = f"{valor:,.{decimales}f}"
    return texto.replace(",", "_").replace(".", ",").replace("_", ".")


def dolares(valor):
    if valor is None:
        return "sin dato"
    decimales = 4 if valor < 0.1 else 2
    return f"US$ {numero(valor, decimales)}"


def plural(n, uno, varios):
    """«1 sesión», «3 sesiones»."""
    return f"{numero(n)} {uno if n == 1 else varios}"


def porcentaje(parte, total):
    return round(100 * parte / total) if total else 0
