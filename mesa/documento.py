"""El informe armado: citas y referencias en normas APA, las cifras del día y la copia en Markdown que queda en el
repositorio. También guarda un PDF de formato sencillo, por si el navegador que imprime la edición no está disponible.
"""
import re
from xml.sax.saxutils import escape

from . import apa, config
from .texto import fecha_larga, latin

TITULO = "Informe diario de inteligencia artificial para negocios"
SIN_NOVEDADES = "Sin novedades verificables en sus fuentes."


def con_cita(texto, cita):
    """«Texto.» + «(Autor, 2026)» -> «Texto (Autor, 2026).» Si el texto termina en un monto en dólares entre paréntesis, la
    cita va en ese mismo paréntesis, como piden las normas APA: «$5.130 millones (US$ 1,5 millones; Autor, 2026)»."""
    texto = (texto or "").strip()
    if not texto:
        return cita + "."
    final = texto[-1] if texto[-1] in ".!?…" else ""
    cuerpo = texto[:-1] if final else texto
    if cita.startswith("(") and re.search(r"\(US\$[^()]*\)$", cuerpo):
        return f"{cuerpo[:-1]}; {cita[1:]}{final or '.'}"
    return f"{cuerpo} {cita}{final or '.'}"


def cifras_del_dia(incluidas, esencial, n=config.CIFRAS_DEL_DIA):
    """Hasta cuatro cifras, una por noticia y de áreas distintas mientras se pueda. La noticia que abre la edición va de
    última, porque su cifra ya está a la vista."""
    abre = esencial[0]["id"] if esencial else ""
    destacadas = [x["id"] for x in esencial]
    con_cifra = sorted((x for x in incluidas if x.get("cifra")),
                       key=lambda x: (x["id"] == abre, x["id"] not in destacadas))
    primeras, areas = [], set()
    for x in con_cifra:
        if x.get("vp") not in areas:
            areas.add(x.get("vp"))
            primeras.append(x)
    elegidas = (primeras + [x for x in con_cifra if x not in primeras])[:n]
    return [{**x["cifra"], "cita": x["cita"]} for x in elegidas] if len(elegidas) >= 3 else []


def armar(fecha, secciones, apertura):
    """El informe listo para dibujar: citas, referencias y cifras, calculadas solo con las noticias que quedaron."""
    incluidas = [x for s in secciones for x in s["noticias"]]
    referencias = apa.construir(incluidas)
    por_id = {x["id"]: x for x in incluidas}
    esencial = [{**e, "cita": por_id[e["id"]]["cita"]} for e in apertura["esencial"] if e["id"] in por_id]
    return {
        "fecha": fecha, "titulo": TITULO, "subtitulo": f"Mesa ejecutiva · {fecha_larga(fecha, con_dia=True)}",
        "lectura": apertura.get("lectura", ""), "esencial": esencial, "cifras": cifras_del_dia(incluidas, esencial),
        "secciones": secciones, "referencias": referencias,
        "montos": apertura.get("montos", "") if any("$" in f"{x['hecho']}{x['implicacion']}" for x in incluidas) else "",
    }


def ajustar(fecha, secciones, apertura, ruta, dibujar, maximo=config.PAGINAS_MAXIMAS):
    """Dibuja el informe y, si pasa de `maximo` páginas, quita noticias hasta que quepa: primero la segunda de las
    secciones con más de una, empezando por la última; nunca deja una sección sin su primera noticia mientras otra tenga
    dos, ni quita las que el editor destacó en el resumen. Devuelve (informe, páginas)."""
    secciones = [{**s, "noticias": list(s["noticias"])} for s in secciones]
    destacadas = {x["id"] for x in apertura["esencial"]}
    while True:
        informe = armar(fecha, secciones, apertura)
        paginas = dibujar(informe, ruta)
        if paginas <= maximo:
            return informe, paginas
        candidatas = ([s for s in secciones if len(s["noticias"]) > 1]
                      or [s for s in secciones if s["noticias"]])
        sobran = [(s, x) for s in reversed(candidatas) for x in reversed(s["noticias"]) if x["id"] not in destacadas]
        if not sobran:
            sobran = [(s, x) for s in reversed(secciones) for x in reversed(s["noticias"]) if x["id"] not in destacadas]
        if not sobran:
            return informe, paginas
        seccion, quitada = sobran[0]
        seccion["noticias"].remove(quitada)
        if not seccion["noticias"]:
            seccion["nota"] = "Hoy no cupo en el informe."


# ------------------------------------------------------------------ Markdown

def _noticia_texto(x):
    claves = "".join(f"\n- {k}." for k in x.get("claves") or [])
    return f"**{x['titular']}.** {con_cita(x['hecho'], x['cita'])} {x['implicacion']}" + (f"\n{claves}" if claves else "")


def markdown(informe):
    """La copia que se lee en GitHub. Los datos completos de cada edición están en su archivo .json."""
    lineas = [f"# {informe['titulo']}", "", informe["subtitulo"], ""]
    if informe["esencial"]:
        lineas += ["## Resumen ejecutivo", ""]
        if informe["lectura"]:
            lineas += [informe["lectura"], ""]
        lineas += [f"- {con_cita(x['frase'], x['cita'])}" for x in informe["esencial"]]
        lineas.append("")
    if informe["cifras"]:
        lineas += ["## Cifras del día", ""]
        lineas += [f"- **{c['valor']}** {con_cita(c['que'], c['cita'])}" for c in informe["cifras"]]
        lineas.append("")
    lineas += ["## Noticias por área", ""]
    for s in informe["secciones"]:
        lineas += [f"### {s['nombre']}", ""]
        if not s["noticias"]:
            lineas += [f"*{s.get('nota') or SIN_NOVEDADES}*", ""]
        for x in s["noticias"]:
            lineas += [_noticia_texto(x), ""]
    if informe["referencias"]:
        lineas += ["## Referencias", ""]
        for r in informe["referencias"]:
            sitio = f" {r['sitio']}" if r["sitio"] else ""
            lineas += [f"{r['autor']} {r['fecha']} *{r['titulo']}*{sitio} {r['url']}", ""]
    if informe.get("montos"):
        lineas += [informe["montos"], ""]
    return "\n".join(lineas).rstrip() + "\n"


# ------------------------------------------------------------------ PDF de respaldo, sin navegador

def _estilos():
    from reportlab.lib.enums import TA_CENTER, TA_LEFT
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import inch
    base = dict(fontName="Helvetica", fontSize=11, leading=13.4, alignment=TA_LEFT)
    return {
        "titulo": ParagraphStyle("titulo", **{**base, "fontName": "Helvetica-Bold", "alignment": TA_CENTER}),
        "subtitulo": ParagraphStyle("subtitulo", **{**base, "alignment": TA_CENTER, "spaceAfter": 6}),
        "n1": ParagraphStyle("n1", **{**base, "fontName": "Helvetica-Bold", "alignment": TA_CENTER,
                                      "spaceBefore": 7, "spaceAfter": 3}),
        "n2": ParagraphStyle("n2", **{**base, "fontName": "Helvetica-Bold", "spaceBefore": 5, "spaceAfter": 1}),
        "parrafo": ParagraphStyle("parrafo", **{**base, "firstLineIndent": 0.5 * inch, "spaceAfter": 3}),
        "vineta": ParagraphStyle("vineta", **{**base, "leftIndent": 0.5 * inch, "bulletIndent": 0.25 * inch,
                                              "spaceAfter": 2}),
        "vacia": ParagraphStyle("vacia", **{**base, "fontName": "Helvetica-Oblique", "firstLineIndent": 0.5 * inch,
                                            "spaceAfter": 3}),
        "referencia": ParagraphStyle("referencia", **{**base, "leftIndent": 0.5 * inch,
                                                      "firstLineIndent": -0.5 * inch, "spaceAfter": 2,
                                                      "splitLongWords": 1}),
    }


def _t(texto):
    return escape(latin(texto))


def _flujo(informe):
    from reportlab.platypus import Paragraph
    e = _estilos()
    f = [Paragraph(_t(informe["titulo"]), e["titulo"]), Paragraph(_t(informe["subtitulo"]), e["subtitulo"])]
    if informe["esencial"]:
        f.append(Paragraph("Resumen ejecutivo", e["n1"]))
        if informe["lectura"]:
            f.append(Paragraph(_t(informe["lectura"]), e["parrafo"]))
        f += [Paragraph(con_cita(_t(x["frase"]), escape(x["cita"])), e["vineta"], bulletText="•")
              for x in informe["esencial"]]
    f.append(Paragraph("Noticias por área", e["n1"]))
    for s in informe["secciones"]:
        f.append(Paragraph(_t(s["nombre"]), e["n2"]))
        if not s["noticias"]:
            f.append(Paragraph(_t(s.get("nota") or SIN_NOVEDADES), e["vacia"]))
        for x in s["noticias"]:
            f.append(Paragraph(f"<b>{_t(x['titular'])}.</b> {con_cita(_t(x['hecho']), escape(x['cita']))} "
                               f"{_t(x['implicacion'])}", e["parrafo"]))
    if informe["referencias"]:
        f.append(Paragraph("Referencias", e["n1"]))
        for r in informe["referencias"]:
            sitio, url = f" {_t(r['sitio'])}" if r["sitio"] else "", escape(r["url"])
            f.append(Paragraph(f"{_t(r['autor'])} {_t(r['fecha'])} <i>{_t(r['titulo'])}</i>{sitio} "
                               f'<a href="{url}" color="black">{url}</a>', e["referencia"]))
    if informe.get("montos"):
        f.append(Paragraph(_t(informe["montos"]), e["parrafo"]))
    return f


def pdf_sencillo(informe, ruta):
    """Dibuja el informe en formato APA corrido, sin navegador, y devuelve cuántas páginas tiene."""
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.units import inch
    from reportlab.platypus import SimpleDocTemplate

    paginas = [0]

    def numerar(lienzo, doc):
        paginas[0] = doc.page
        lienzo.saveState()
        lienzo.setFont("Helvetica", 11)
        lienzo.drawRightString(letter[0] - inch, letter[1] - 0.5 * inch, str(doc.page))
        lienzo.restoreState()

    doc = SimpleDocTemplate(str(ruta), pagesize=letter, leftMargin=inch, rightMargin=inch, topMargin=inch,
                            bottomMargin=inch, title=latin(informe["titulo"]), author="Mesa ejecutiva",
                            subject=latin(informe["subtitulo"]))
    doc.build(_flujo(informe), onFirstPage=numerar, onLaterPages=numerar)
    return paginas[0]
