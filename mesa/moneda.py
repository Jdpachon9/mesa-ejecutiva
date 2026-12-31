"""Los montos de las noticias, en pesos colombianos.

El modelo escribe cada monto como aparece en la noticia, porque solo así se puede comprobar contra el original. Después,
este módulo lo convierte: «US$ 1.500 millones» queda «$5,13 billones (US$ 1.500 millones)» y «20 millones de euros»,
«$72.500 millones». La tasa del dólar es la TRM que certifica la Superintendencia Financiera; las demás salen de los
tipos de cambio de referencia del Banco Central Europeo.
"""
import json
import math
import re
from datetime import date, timedelta
from xml.etree import ElementTree

from . import config
from .texto import EN_LETRAS, fecha_larga, sin_tildes

TRM = "https://www.datos.gov.co/resource/mcec-87by.json?$order=vigenciadesde%20DESC&$limit=1"
BCE = "https://www.ecb.europa.eu/stats/eurofxref/eurofxref-daily.xml"
DIAS_DE_RESPALDO = 10       # si un servicio no responde, sirven las tasas guardadas en los últimos días

SIMBOLOS = {"US$": "USD", "USD": "USD", "CA$": "CAD", "C$": "CAD", "AU$": "AUD", "A$": "AUD", "NZ$": "NZD", "HK$": "HKD",
            "S$": "SGD", "R$": "BRL", "€": "EUR", "EUR": "EUR", "£": "GBP", "GBP": "GBP", "¥": "JPY", "₹": "INR", "₩": "KRW"}
# Nombre de la moneda (sin tildes) -> código. Las que no tienen código no se pueden convertir.
NOMBRES = {
    r"dolar(?:es)? canadienses?": "CAD", r"dolar(?:es)? australianos?": "AUD", r"dolar(?:es)? neozelandes(?:es)?": "NZD",
    r"dolar(?:es)? de hong kong": "HKD", r"dolar(?:es)? de singapur": "SGD", r"dolar(?:es)? taiwanes(?:es)?": "",
    r"dolar(?:es)?(?: estadounidenses?)?": "USD", r"dollars?": "USD", r"euros?": "EUR", r"libras?(?: esterlinas?)?": "GBP",
    r"pounds?(?: sterling)?": "GBP", r"yen(?:es)?": "JPY", r"yuan(?:es)?|renminbis?": "CNY", r"reales": "BRL",
    r"rupias? indonesias?": "IDR", r"rupias?|rupees?": "INR", r"won(?:es|s)?": "KRW", r"francos? suizos?": "CHF",
    r"coronas? suecas?": "SEK", r"coronas? noruegas?": "NOK", r"coronas? danesas?": "DKK", r"pesos? mexicanos?": "MXN",
    r"liras? turcas?": "TRY", r"rands?": "ZAR", r"zlotys?": "PLN", r"she?queles|sequeles": "ILS",
    r"pesos? (?:argentinos?|chilenos?|uruguayos?|dominicanos?|cubanos?)|soles|rublos?|riyales|dirhams?|bitcoins?": ""}
ESCALAS = {"mil millones": 1e9, "miles de millones": 1e9, "millones": 1e6, "millon": 1e6, "billones": 1e12, "billon": 1e12,
           "mil": 1e3, "billion": 1e9, "bn": 1e9, "million": 1e6, "mn": 1e6, "trillion": 1e12, "tn": 1e12, "thousand": 1e3,
           "crore": 1e7, "lakh": 1e5, "k": 1e3, "m": 1e6, "b": 1e9, "t": 1e12}

_N, _E = r"(?:\d[\d.,]*\d|\d)(?![.,]?\d)", r"mil(?:es de)? millones|millones|millon|billones|billon|mil"
_S = "|".join(re.escape(s) for s in SIMBOLOS)
_M = "|".join(NOMBRES)
_FIN = r"(?![\w$%])(?!\s?(?:million|billion|trillion|thousand|mm?|bn?|k)\b)"
MONTO = re.compile(rf"(?<![\w.,-])(?:(?P<s>{_S})\s?(?P<n>{_N})(?:\s(?P<e>{_E}))?(?:\sde\sdolares)?{_FIN}"
                   rf"|(?P<n2>{_N})\s(?:(?P<e2>{_E})\s(?:de\s)?)?(?P<m>{_M})\b)", re.I)
# «entre US$ 10 y US$ 20 millones»: la escala del segundo monto también es la del primero
RANGO = re.compile(rf"(?<![\w.,-])(?:(?P<s>{_S})\s?)?(?P<a>{_N})(?P<nexo>\s(?:y|a|o|hasta)\s|\s?[-–]\s?)(?:(?P<s2>{_S})\s?)?(?P<b>{_N})"
                   rf"\s(?P<e>{_E})(?:\sde\s(?P<m>{_M}))?\b", re.I)
SIN_CIFRAS = re.compile(rf"[€£¥₹₩]|\b(?:mil|cien|cientos|miles|millon|millones|billon|billones|dos|tres|cuatro|cinco|seis|siete|"
                        rf"ocho|nueve|diez)\s(?:de\s)?(?:{_M})\b", re.I)
EN_FUENTE = re.compile(
    rf"(?:(?P<s>{_S}|NT\$|COP|\$|Rs\.?)\s?)?(?P<n>{_N}|\b(?:a|an|half an?|{'|'.join(p for p, v in EN_LETRAS.items() if v <= 90)})\b)"
    rf"(?:[\s-]?(?P<e>{_E}|million|billion|trillion|thousand|crore|lakh|bn|mn|tn|[kmbt])\b)?(?:[\s-](?:de\s)?(?P<m>{_M})\b)?", re.I)


# ------------------------------------------------------------------ tasas

def tasas_del_dia(bajar, hoy, ruta=None):
    """{"fecha", "pesos": {moneda: pesos por unidad}} con las tasas más recientes, o las guardadas si un servicio no
    responde. None si no hay unas confiables: los dólares se dejan como están y los demás montos se omiten."""
    ruta = ruta or config.ARCHIVO_ESTADO.parent / "tasas.json"
    try:
        trm = json.loads(bajar(TRM)[0])[0]
        dolar, euro = float(trm["valor"]), {"EUR": 1.0}
        for cubo in ElementTree.fromstring(bajar(BCE)[0]).iter():
            if cubo.get("currency"):
                euro[cubo.get("currency")] = float(cubo.get("rate"))
        if not 1000 < dolar < 10000 or not 0.7 < euro["USD"] < 1.7:
            raise ValueError(f"tasas fuera de lo esperado: {dolar} pesos por dólar y {euro['USD']} dólares por euro")
        tasas = {"fecha": trm["vigenciadesde"][:10],
                 "pesos": {m: dolar if m == "USD" else round(dolar * euro["USD"] / v, 6) for m, v in sorted(euro.items())}}
        ruta.parent.mkdir(parents=True, exist_ok=True)
        ruta.write_text(json.dumps(tasas, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        return tasas
    except Exception as error:      # la edición no depende de estos servicios
        print(f"::warning::No se pudieron leer las tasas de cambio ({type(error).__name__}: {error}).")
    try:
        guardadas = json.loads(ruta.read_text(encoding="utf-8"))
        return guardadas if date.fromisoformat(guardadas["fecha"]) >= hoy - timedelta(days=DIAS_DE_RESPALDO) else None
    except (FileNotFoundError, ValueError, KeyError):
        return None


def nota(tasas):
    """La aclaración que acompaña a cada edición con montos convertidos."""
    dolar = f"{tasas['pesos']['USD']:,.2f}".translate(str.maketrans(",.", ".,"))
    return (f"Los montos se convirtieron a pesos con la TRM del {fecha_larga(date.fromisoformat(tasas['fecha']))} "
            f"(${dolar} por dólar).")


# ------------------------------------------------------------------ lectura de montos

def _plano(texto):
    """Sin tildes y con espacios simples, pero del mismo largo, para que las posiciones coincidan con las del original."""
    plano = "".join(sin_tildes(c)[:1] or " " for c in str(texto or ""))
    return re.sub(r"\s", " ", plano)


def _numero(bruto, idioma="es"):
    miles, decimal = ("\\.", ",") if idioma == "es" else (",", ".")
    if re.fullmatch(rf"\d{{1,3}}(?:{miles}\d{{3}})+(?:\{decimal}\d+)?", bruto):
        bruto = re.sub(miles, "", bruto)
    return float(bruto.replace(",", ".")) if bruto.count(".") + bruto.count(",") <= 1 else None


def _escala(palabra):
    return ESCALAS[re.sub(r"\s+", " ", palabra.lower())] if palabra else 1


def _moneda(simbolo, nombre):
    if simbolo:
        return SIMBOLOS.get(simbolo.upper(), "")
    return next((codigo for patron, codigo in NOMBRES.items() if re.fullmatch(patron, nombre or "", re.I)), "")


def montos(texto):
    """[(inicio, fin, valores, moneda, nexo)] de los montos en moneda extranjera de una nota. Un rango trae dos valores."""
    plano, hallados = _plano(texto), []
    for m in RANGO.finditer(plano):
        otra_cosa = m["s"] and not (m["s2"] or m["m"]) and plano[m.end():m.end() + 4] == " de "     # «US$ 5 y 3 millones de personas»
        if not (m["s"] or m["m"]) or (m["s2"] and m["s2"].upper() != (m["s"] or "").upper()) or otra_cosa:
            continue
        a, b = _numero(m["a"]), _numero(m["b"])
        if a and b and 0.01 <= a / b <= 20:
            hallados.append((m.start(), m.end(), [a * _escala(m["e"]), b * _escala(m["e"])], _moneda(m["s"], m["m"]), m["nexo"]))
    for m in MONTO.finditer(plano):
        valor = _numero(m["n"] or m["n2"])
        if valor and not any(m.start() < fin and inicio < m.end() for inicio, fin, *_ in hallados):
            hallados.append((m.start(), m.end(), [valor * _escala(m["e"] or m["e2"])], _moneda(m["s"], m["m"]), ""))
    return sorted(hallados)


def _en_la_fuente(texto, idioma):
    """[(valor, moneda)] de las cantidades de la noticia original; la moneda es None si no se menciona."""
    plano, cantidades, previa = _plano(texto), [], None
    for m in EN_FUENTE.finditer(plano):
        bruto = m["n"].lower()
        valor = _numero(m["n"], idioma) if bruto[0].isdigit() else (0.5 if bruto.startswith("half") else EN_LETRAS.get(bruto, 1))
        if valor is None or not (bruto[0].isdigit() or m["e"]):
            continue
        moneda = None
        if m["m"] or (m["s"] or "").upper() in SIMBOLOS:
            moneda = _moneda(m["s"] if (m["s"] or "").upper() in SIMBOLOS else None, m["m"])
        elif m["s"] == "$" and idioma == "en":
            moneda = "USD"
        elif m["s"] and m["s"] != "$":
            moneda = "INR" if m["s"].lower().startswith("rs") else m["s"].upper()
        if m["e"] and previa and re.fullmatch(r"\s?(?:to|and|or|y|a|o|hasta|-|–)\s?", plano[previa[1]:m.start()], re.I):
            cantidades.append((previa[0] * _escala(m["e"]), previa[2] or moneda))       # «$10 to $20 million»
        cantidades.append((valor * _escala(m["e"]), moneda))
        previa = None if m["e"] else (valor, m.end(), moneda)
    return cantidades


def problemas(texto, fuente, idioma, tasas):
    """Lo que hay que corregir antes de aceptar un texto: montos que no se pueden convertir, o cuya escala o moneda no es la
    de la noticia. Un error de escala («billion» no es «billón») se multiplicaría al convertir."""
    hallados, plano, avisos = montos(texto), _plano(texto), []
    fuente = _en_la_fuente(fuente, idioma) if hallados else []
    cerca = lambda x, y: abs(x - y) <= 0.01 * y
    for inicio, fin, valores, moneda, _ in hallados:
        escrito = texto[inicio:fin]
        if moneda != "USD" and moneda not in (tasas or {}).get("pesos", {}):
            avisos.append(f"«{escrito}» está en una moneda que no se puede convertir a pesos; cuenta el hecho sin ese monto")
            continue
        for v in valores:
            iguales = {m for x, m in fuente if cerca(x, v)}
            if iguales and moneda not in iguales and None not in iguales:
                avisos.append(f"la moneda de «{escrito}» no es la de la noticia")
            elif not iguales and any(cerca(x * f, v) for x, _ in fuente for f in (1e3, 1e-3, 1e6, 1e-6)):
                avisos.append(f"la escala de «{escrito}» no es la de la noticia: «billion» son mil millones y «trillion», un billón")
    resto = plano
    for inicio, fin, *_ in reversed(hallados):
        resto = resto[:inicio] + "#" * (fin - inicio) + resto[fin:]
    m = SIN_CIFRAS.search(resto)
    if m and "dolar" not in m.group(0).lower():
        avisos.append(f"«{texto[m.start():m.end()]}» no se puede convertir a pesos; escribe el monto con cifras o cuenta el hecho sin él")
    if idioma == "en" and re.search(r"(?<![\w$])\$\s?\d", resto):
        avisos.append("los montos en dólares se escriben con «US$»; «$» solo se usa para pesos colombianos")
    return avisos


# ------------------------------------------------------------------ conversión

def pesos(valor):
    """Un monto en pesos, con tres cifras significativas: «$68.400», «$34,2 millones», «$5.130 millones», «$3,18 billones»."""
    if valor < 1:
        return "$" + f"{valor:.2f}".replace(".", ",")
    valor = round(valor, min(0, 2 - math.floor(math.log10(valor))))
    unidad, singular, plural = next((u, s, p) for u, s, p in ((1e12, "billón", "billones"), (1e6, "millón", "millones"), (1, "", ""))
                                    if valor >= u)
    x = valor / unidad
    texto = f"{x:,.{0 if unidad == 1 or x >= 100 else 1 if x >= 10 else 2}f}".translate(str.maketrans(",.", ".,"))
    if "," in texto:
        texto = texto.rstrip("0").rstrip(",")
    return f"${texto} {singular if texto == '1' else plural}".rstrip()


def _dolares(escrito):
    """«2.000 millones de dólares» y «USD 2.000 millones» -> «US$ 2.000 millones»."""
    return "US$ " + re.sub(r"^(?:US\$|USD)\s?|\s(?:de\s)?d[oó]lares?(?:\sestadounidenses?)?$", "", escrito, flags=re.I)


def convertir(texto, tasas, vistos=None, breve=False):
    """El texto con sus montos en pesos. Los dólares quedan entre paréntesis la primera vez que aparece cada monto en la nota
    (`vistos`), salvo en los titulares (`breve`) y dentro de otro paréntesis."""
    if not tasas:
        return texto
    vistos, salida, final = set() if vistos is None else vistos, "", 0
    for inicio, fin, valores, moneda, nexo in montos(texto):
        if moneda not in tasas["pesos"]:
            continue
        antes, despues = texto[:inicio], texto[fin:]
        dentro = antes.count("(") > antes.count(")")
        if re.match(r"\s?\((?:unos |cerca de |aproximadamente )?\$", despues) or (dentro and re.search(r"\$\s?\d[^()]*\([^()]*$", antes)):
            continue        # la noticia ya trae el equivalente en pesos
        en_pesos = (nexo if nexo.strip() not in "-–" else " a ").join(pesos(v * tasas["pesos"][moneda]) for v in valores)
        clave = tuple(round(v, 2) for v in valores)
        if moneda == "USD" and not (breve or dentro or clave in vistos):
            en_pesos += f" ({_dolares(texto[inicio:fin])})"
        vistos.add(clave)
        salida += texto[final:inicio] + en_pesos
        final = fin
    return salida + texto[final:]


def nota_en_pesos(x, tasas):
    """Una noticia redactada, con sus montos en pesos. El título original de la referencia no cambia."""
    vistos, y = set(), dict(x)
    y["titular"] = convertir(x["titular"], tasas, breve=True)
    for campo in ("hecho", "implicacion"):
        y[campo] = convertir(x[campo], tasas, vistos)
    if x.get("claves"):
        y["claves"] = [convertir(k, tasas, vistos) for k in x["claves"]]
    if x.get("cifra"):
        y["cifra"] = cifra_en_pesos(x["cifra"], tasas)
    return y


def cifra_en_pesos(c, tasas):
    """La cifra del día en pesos; si venía en dólares, ese valor acompaña a la explicación."""
    valor = convertir(c["valor"], tasas, breve=True)
    if valor == c["valor"]:
        return {**c, "que": convertir(c["que"], tasas)}
    en_dolares = [_dolares(c["valor"][i:f]) for i, f, _, moneda, _ in montos(c["valor"]) if moneda == "USD"]
    que = convertir(c["que"], tasas, breve=True)
    return {**c, "valor": valor, "que": f"{que} ({en_dolares[0]})" if en_dolares else que}


def edicion_en_pesos(secciones, apertura, tasas):
    """(secciones, apertura) con todos los montos en pesos y la nota que lo explica, si hubo alguno."""
    if not tasas:
        return secciones, apertura
    nuevas = [{**s, "noticias": [nota_en_pesos(x, tasas) for x in s["noticias"]]} for s in secciones]
    abre = {**apertura, "esencial": [{**f, "frase": convertir(f["frase"], tasas)} for f in apertura["esencial"]],
            "lectura": convertir(apertura.get("lectura", ""), tasas, breve=True)}
    if (nuevas, abre) != (secciones, apertura):
        abre["montos"] = nota(tasas)
    return nuevas, abre
