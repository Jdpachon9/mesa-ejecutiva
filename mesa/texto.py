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


# Los números pequeños suelen venir en letras en la noticia y en cifras en el resumen
EN_LETRAS = {p: n for n, nombres in enumerate([
    "", "one uno una", "two dos", "three tres", "four cuatro", "five cinco", "six seis", "seven siete", "eight ocho",
    "nine nueve", "ten diez", "eleven once", "twelve doce", "thirteen trece", "fourteen catorce", "fifteen quince"])
    for p in nombres.split()} | {"twenty": 20, "veinte": 20, "thirty": 30, "treinta": 30, "forty": 40, "cuarenta": 40,
                                 "fifty": 50, "cincuenta": 50, "half": 50, "mitad": 50, "hundred": 100, "cien": 100,
                                 "thousand": 1000, "mil": 1000}
CENTENAS = {"doscient": 200, "trescient": 300, "cuatrocient": 400, "quinient": 500, "seiscient": 600, "setecient": 700,
            "ochocient": 800, "novecient": 900}


# Porcentajes escritos en letras, para dejarlos en cifras
_UNIDADES = "cero uno dos tres cuatro cinco seis siete ocho nueve".split()
_HASTA_CIEN = {p: n for n, p in enumerate(
    _UNIDADES + "diez once doce trece catorce quince dieciseis diecisiete dieciocho diecinueve veinte veintiuno veintidos "
                "veintitres veinticuatro veinticinco veintiseis veintisiete veintiocho veintinueve".split())}
_HASTA_CIEN |= {p: 10 * n for n, p in enumerate("treinta cuarenta cincuenta sesenta setenta ochenta noventa cien".split(), 3)}
_HASTA_CIEN |= {"un": 1, "veintiun": 21}
_EN_PORCENTAJE = re.compile(r"\b(?:([a-záéíóúü]+)\s+y\s+)?([a-záéíóúü]+|\d[\d.,]*)\s+por\s+ciento\b", re.I)


def porcentajes_en_cifras(texto):
    """«cincuenta y dos por ciento» -> «52 %», «45 por ciento» -> «45 %» y «45%» -> «45 %»."""
    def cambiar(m):
        decena, final = (sin_tildes(g or "").lower() for g in m.groups())
        if final[0].isdigit():
            return f"{m.group(1)} y {final} %" if decena else f"{final} %"
        if final not in _HASTA_CIEN:
            return m.group(0)
        if not decena:
            return f"{_HASTA_CIEN[final]} %"
        if _HASTA_CIEN.get(decena, 0) >= 30 and _HASTA_CIEN[final] < 10:
            return f"{_HASTA_CIEN[decena] + _HASTA_CIEN[final]} %"
        return f"{m.group(1)} y {_HASTA_CIEN[final]} %"
    return re.sub(r"(\d)%", r"\1 %", _EN_PORCENTAJE.sub(cambiar, str(texto or "")))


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


# Plazos: «menos de cinco meses», «under five months», «14-day». Se comparan en días, porque la noticia puede decir
# «12 months» y el resumen «un año»
_CANTIDADES = {p: n for p, n in EN_LETRAS.items() if n <= 90 and p not in ("half", "mitad")} | _HASTA_CIEN | {"a": 1, "an": 1}
_DIAS_DE = {"hora": 1 / 24, "hour": 1 / 24, "dia": 1, "day": 1, "semana": 7, "week": 7, "mes": 30.4, "month": 30.4,
            "trimestre": 91, "quarter": 91, "ano": 365, "year": 365, "decada": 3650, "decade": 3650}
_PLAZO = re.compile(r"\b(?:([a-z]+)[\s-](?:y[\s-]([a-z]+)[\s-])?|(\d[\d.,]*)[\s-])(?:de\s)?("
                    + "|".join(sorted(_DIAS_DE, key=len, reverse=True)) + r")(?:e?s)?\b")


def plazos(texto):
    """[(plazo como está escrito, días)] de un texto en español o en inglés."""
    encontrados = []
    for m in _PLAZO.finditer(normalizar(texto)):
        decena, unidad, digitos, medida = m.groups()
        if decena in ("a", "an") and not re.search(r"(hour|day|week|month|quarter|year|decade)$", m.group(0)):
            continue        # «de días a horas»: esa «a» no es una cantidad
        if digitos:
            cantidad = next(iter(cifras(digitos)), None)
        elif unidad:
            cantidad = _CANTIDADES[decena] + _CANTIDADES[unidad] if decena in _CANTIDADES and unidad in _CANTIDADES else None
        else:
            cantidad = _CANTIDADES.get(decena)
        if cantidad:
            encontrados.append((m.group(0), cantidad * _DIAS_DE[medida]))
    return encontrados


def plazos_sin_respaldo(resumen, fuente):
    """Plazos del resumen que no aparecen en la fuente, con un margen del 5 % por la conversión de unidades."""
    disponibles = [dias for _, dias in plazos(fuente)]
    return [f"«{t}»" for t, dias in plazos(resumen) if not any(abs(dias - d) <= 0.05 * d for d in disponibles)]


def cifras_sin_respaldo(resumen, fuente):
    """Cifras y plazos del resumen que no aparecen en la fuente. Se acepta el cambio de escala entre «billion» y «mil
    millones» (1,5 frente a 1.500) y los porcentajes escritos de otra forma."""
    sin_plazo = plazos_sin_respaldo(resumen, fuente)
    fuente, resumen = normalizar(fuente), normalizar(resumen)
    disponibles = cifras(fuente) | {float(EN_LETRAS[p]) for p in re.findall(r"[a-z]+", fuente) if p in EN_LETRAS}
    disponibles |= {100.0 * EN_LETRAS[p] for p in re.findall(r"\b([a-z]+) hundred\b", fuente) if p in EN_LETRAS}
    disponibles |= {float(n) for raiz, n in CENTENAS.items() if raiz in fuente}
    faltan = []
    for n in sorted(cifras(resumen) | {float(n) for raiz, n in CENTENAS.items() if raiz in resumen}):
        if n in disponibles or any(abs(n - d * f) < 1e-6 for d in disponibles for f in (1000, 0.001, 100, 0.01)):
            continue
        faltan.append(n)
    return faltan + sin_plazo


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
