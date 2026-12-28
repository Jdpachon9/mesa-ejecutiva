"""Citas y referencias en normas APA, séptima edición, con las convenciones de la versión en español
(«y» en lugar de «&», fechas como «2026, 17 de diciembre»).

Las noticias se citan como páginas de sitios de noticias: autor, fecha, título en cursiva, sitio y URL. Cuando la nota
no trae autor, el autor es la organización o el medio, y el nombre del sitio no se repite.
"""
import re

from .texto import MESES, normalizar, sin_rastreo

PARTICULAS = {"de", "del", "la", "las", "los", "van", "von", "der", "den", "da", "das", "do", "dos", "di", "du", "le",
              "ten", "ter", "y"}
SUFIJOS = {"jr", "jr.", "sr", "sr.", "ii", "iii", "iv"}


def _iniciales(nombres):
    iniciales = []
    for nombre in nombres:
        partes = [p for p in nombre.split("-") if p]
        iniciales.append("-".join(p[0].upper() + "." for p in partes))
    return " ".join(iniciales)


def es_persona(nombre):
    """Una persona tiene entre dos y cinco palabras, sin cifras ni palabras de organización."""
    palabras = nombre.split()
    if not 2 <= len(palabras) <= 5 or re.search(r"\d", nombre):
        return False
    organizacion = {"staff", "team", "equipo", "redacción", "redaccion", "news", "editors", "editorial", "inc",
                    "llc", "group", "media", "press", "desk", "blog", "newsroom", "agencia", "reuters"}
    return not any(p.lower().strip(".,") in organizacion for p in palabras)


def separar(nombre, espanol=False):
    """(apellidos, [nombres]) de «Marlize van Romburgh» -> («van Romburgh», ["Marlize"]). En medios en español, un
    nombre de cuatro palabras se lee como dos nombres y dos apellidos («Juan David Pachón Moya»)."""
    palabras = [p for p in nombre.split() if p.lower() not in SUFIJOS]
    corte = len(palabras) - 2 if espanol and len(palabras) == 4 else len(palabras) - 1
    while corte > 1 and palabras[corte - 1].lower() in PARTICULAS:
        corte -= 1
    return " ".join(palabras[corte:]), palabras[:corte]


def autor_referencia(nombre, espanol=False):
    """«Andrew Hutchinson» -> «Hutchinson, A.»; una organización queda igual."""
    if not es_persona(nombre):
        return nombre
    apellidos, nombres = separar(nombre, espanol)
    return f"{apellidos}, {_iniciales(nombres)}"


def autor_cita(nombre, espanol=False):
    if not es_persona(nombre):
        return nombre
    return separar(nombre, espanol)[0]


def lista_autores(autores, espanol=False):
    """Autores de la referencia: «A, B. y C, D.»; con más de 20, los 19 primeros, puntos suspensivos y el último."""
    formados = [autor_referencia(a, espanol) for a in autores]
    if len(formados) > 20:
        formados = formados[:19] + ["…", formados[-1]]
        return ", ".join(formados)
    if len(formados) == 1:
        return formados[0]
    return ", ".join(formados[:-1]) + " y " + formados[-1]


def cita_base(entrada):
    """El texto de la cita en el párrafo, sin el año: «Hutchinson», «Hammers y Teare», «Teare et al.», «OpenAI»."""
    autores = entrada.get("autores") or []
    es = entrada.get("idioma") == "es"
    if not autores:
        return entrada["medio"]
    if len(autores) == 1:
        return autor_cita(autores[0], es)
    if len(autores) == 2:
        return f"{autor_cita(autores[0], es)} y {autor_cita(autores[1], es)}"
    return f"{autor_cita(autores[0], es)} et al."


def fecha_referencia(fecha):
    return f"{fecha.year}, {fecha.day} de {MESES[fecha.month - 1]}"


def construir(entradas):
    """Asigna a cada entrada su cita y su referencia. Si dos fuentes coinciden en autor y año, llevan letras (2026a,
    2026b), ordenadas por título. Devuelve las referencias en orden alfabético."""
    grupos = {}
    for e in entradas:
        es = e.get("idioma") == "es"
        clave = (normalizar(lista_autores(e["autores"], es) if e.get("autores") else e["medio"]), e["fecha"].year)
        grupos.setdefault(clave, []).append(e)
    for grupo in grupos.values():
        grupo.sort(key=lambda x: normalizar(x["titulo"]))
        letras = "abcdefghijklmnopqrstuvwxyz"
        for i, e in enumerate(grupo):
            e["anio_cita"] = f"{e['fecha'].year}{letras[i] if len(grupo) > 1 else ''}"
            e["cita"] = f"({cita_base(e)}, {e['anio_cita']})"

    referencias = []
    for e in entradas:
        autor = lista_autores(e["autores"], e.get("idioma") == "es") if e.get("autores") else e["medio"]
        sitio = "" if not e.get("autores") else e["medio"]
        fecha = fecha_referencia(e["fecha"])
        if e["anio_cita"] != str(e["fecha"].year):
            fecha = fecha.replace(str(e["fecha"].year), e["anio_cita"], 1)
        referencias.append({
            "id": e["id"], "orden": normalizar(f"{autor} {e['anio_cita']} {e['titulo']}"),
            "autor": autor if autor.endswith(".") else autor + ".",
            "fecha": f"({fecha}).", "titulo": e["titulo"].rstrip(". ") + ".",
            "sitio": f"{sitio}." if sitio else "", "url": sin_rastreo(e["enlace"])})
    referencias.sort(key=lambda r: r["orden"])
    return referencias


def referencia_texto(r):
    """La referencia como texto plano (para el correo en texto y el Markdown sin cursivas)."""
    partes = [r["autor"], r["fecha"], r["titulo"]]
    if r["sitio"]:
        partes.append(r["sitio"])
    partes.append(r["url"])
    return " ".join(partes)
