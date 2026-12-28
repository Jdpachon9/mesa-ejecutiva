"""El informe en sus cuatro formas: PDF (máximo dos páginas, formato APA 7), HTML para el correo y la página,
Markdown para el archivo del repositorio y texto plano para los lectores de correo que no muestran HTML.

Formato APA 7 aplicado: fuente Arial 11 (Helvetica en el PDF, de métrica equivalente), márgenes de 2,54 cm, número de
página arriba a la derecha, títulos de nivel 1 centrados en negrita y de nivel 2 alineados a la izquierda en negrita,
texto alineado a la izquierda, citas autor-fecha y referencias con sangría francesa en orden alfabético. Para que el
informe quepa en dos páginas se usa interlineado sencillo.
"""
from html import escape as escape_html
from xml.sax.saxutils import escape

from . import apa, config
from .texto import fecha_larga, latin

TITULO = "Informe diario de inteligencia artificial para negocios"


def con_cita(texto, cita):
    """«Texto.» + «(Autor, 2026)» -> «Texto (Autor, 2026).»"""
    texto = (texto or "").strip()
    if not texto:
        return cita + "."
    final = texto[-1] if texto[-1] in ".!?…" else ""
    cuerpo = texto[:-1] if final else texto
    return f"{cuerpo} {cita}{final or '.'}"


def armar(fecha, secciones, esencial, notas=None):
    """El informe listo para dibujar: citas y referencias calculadas solo con las noticias que quedaron."""
    incluidas = [x for s in secciones for x in s["noticias"]]
    referencias = apa.construir(incluidas)
    por_id = {x["id"]: x for x in incluidas}
    return {
        "fecha": fecha, "titulo": TITULO, "subtitulo": f"Mesa ejecutiva · {fecha_larga(fecha, con_dia=True)}",
        "esencial": [{**e, "cita": por_id[e["id"]]["cita"]} for e in esencial if e["id"] in por_id],
        "secciones": secciones, "referencias": referencias, "notas": notas or {},
    }


# ------------------------------------------------------------------ PDF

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


def _parrafo_noticia(x):
    if x.get("sin_resumen"):
        cuerpo = con_cita(_t(x["hecho"]) or "Resumen no disponible", escape(x["cita"]))
        return f"<b>{_t(x['titular'])}.</b> {cuerpo}"
    return f"<b>{_t(x['titular'])}.</b> {con_cita(_t(x['hecho']), escape(x['cita']))} {_t(x['implicacion'])}"


def _referencia_pdf(r):
    sitio = f" {_t(r['sitio'])}" if r["sitio"] else ""
    url = escape(r["url"])
    return (f"{_t(r['autor'])} {_t(r['fecha'])} <i>{_t(r['titulo'])}</i>{sitio} "
            f'<a href="{url}" color="black">{url}</a>')


def _flujo(informe):
    from reportlab.platypus import Paragraph
    e = _estilos()
    f = [Paragraph(_t(informe["titulo"]), e["titulo"]), Paragraph(_t(informe["subtitulo"]), e["subtitulo"])]
    if informe["esencial"]:
        f.append(Paragraph("Lo esencial del día", e["n1"]))
        for x in informe["esencial"]:
            f.append(Paragraph(con_cita(_t(x["frase"]), escape(x["cita"])), e["vineta"], bulletText="•"))
    f.append(Paragraph("Novedades por vicepresidencia", e["n1"]))
    for s in informe["secciones"]:
        f.append(Paragraph(_t(s["nombre"]), e["n2"]))
        if not s["noticias"]:
            f.append(Paragraph(_t(s.get("nota") or "Sin novedades verificables en sus fuentes."), e["vacia"]))
        for x in s["noticias"]:
            f.append(Paragraph(_parrafo_noticia(x), e["parrafo"]))
    if informe["referencias"]:
        f.append(Paragraph("Referencias", e["n1"]))
        for r in informe["referencias"]:
            f.append(Paragraph(_referencia_pdf(r), e["referencia"]))
    return f


def pdf(informe, ruta):
    """Dibuja el PDF y devuelve cuántas páginas tiene."""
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


def pdf_ajustado(fecha, secciones, esencial, ruta, notas=None, maximo=config.PAGINAS_MAXIMAS, dibujar=None):
    """Genera el PDF y, si pasa de `maximo` páginas, quita noticias hasta que quepa: primero la segunda noticia de las
    secciones con más de una, empezando por la última; nunca deja una sección sin su primera noticia mientras otra
    tenga dos. Devuelve (informe, páginas)."""
    secciones = [{**s, "noticias": list(s["noticias"])} for s in secciones]
    esencial = list(esencial)
    while True:
        informe = armar(fecha, secciones, esencial, notas)
        paginas = (dibujar or pdf)(informe, ruta)
        if paginas <= maximo:
            return informe, paginas
        con_varias = [s for s in secciones if len(s["noticias"]) > 1]
        con_alguna = [s for s in secciones if s["noticias"]]
        if con_varias:
            quitada = con_varias[-1]["noticias"].pop()
        elif len(esencial) > 2:
            esencial.pop()
            continue
        elif con_alguna:
            seccion = con_alguna[-1]
            quitada = seccion["noticias"].pop()
            seccion["nota"] = "Hoy no cupo en las dos páginas del informe."
        elif esencial:
            esencial.pop()
            continue
        else:
            return informe, paginas
        esencial = [x for x in esencial if x["id"] != quitada["id"]]


# ------------------------------------------------------------------ HTML

def _noticia_html(x):
    titular = f"<strong>{escape_html(x['titular'])}.</strong>"
    if x.get("sin_resumen"):
        return f"{titular} {escape_html(con_cita(x['hecho'] or 'Resumen no disponible', x['cita']))}"
    return f"{titular} {escape_html(con_cita(x['hecho'], x['cita']))} {escape_html(x['implicacion'])}"


def _referencia_html(r):
    sitio = f" {escape_html(r['sitio'])}" if r["sitio"] else ""
    url = escape_html(r["url"])
    return (f"{escape_html(r['autor'])} {escape_html(r['fecha'])} <em>{escape_html(r['titulo'])}</em>{sitio} "
            f'<a href="{url}" style="color:#1f4e79;word-break:break-all">{url}</a>')


def cuerpo_html(informe):
    """El informe como bloque HTML con estilos en línea (los clientes de correo ignoran las hojas de estilo)."""
    p = "margin:0 0 10px 0;line-height:1.5"
    h1 = "font-size:16px;text-align:center;margin:22px 0 8px 0"
    h2 = "font-size:15px;margin:16px 0 6px 0;color:#1f2933"
    partes = [f'<h1 style="font-size:19px;text-align:center;margin:0 0 4px 0">{escape_html(informe["titulo"])}</h1>',
              f'<p style="text-align:center;color:#52606d;margin:0 0 16px 0">{escape_html(informe["subtitulo"])}</p>']
    if informe["esencial"]:
        partes.append(f'<h2 style="{h1}">Lo esencial del día</h2><ul style="padding-left:22px;margin:0 0 8px 0">')
        for x in informe["esencial"]:
            partes.append(f'<li style="{p}">{escape_html(con_cita(x["frase"], x["cita"]))}</li>')
        partes.append("</ul>")
    partes.append(f'<h2 style="{h1}">Novedades por vicepresidencia</h2>')
    for s in informe["secciones"]:
        partes.append(f'<h3 style="{h2}">{escape_html(s["nombre"])}</h3>')
        if not s["noticias"]:
            partes.append(f'<p style="{p};font-style:italic;color:#52606d">'
                          f'{escape_html(s.get("nota") or "Sin novedades verificables en sus fuentes.")}</p>')
        for x in s["noticias"]:
            partes.append(f'<p style="{p}">{_noticia_html(x)}</p>')
    if informe["referencias"]:
        partes.append(f'<h2 style="{h1}">Referencias</h2>')
        for r in informe["referencias"]:
            partes.append(f'<p style="{p};padding-left:36px;text-indent:-36px">{_referencia_html(r)}</p>')
    return "\n".join(partes)


def correo_html(informe, pie):
    return (f'<div style="font-family:Arial,Helvetica,sans-serif;font-size:15px;color:#1f2933;max-width:680px;'
            f'margin:0 auto;padding:8px">{cuerpo_html(informe)}'
            f'<p style="margin:24px 0 0 0;font-size:12px;color:#7b8794;line-height:1.5">{escape_html(pie)}</p></div>')


# ------------------------------------------------------------------ Markdown y texto plano

def _noticia_texto(x):
    if x.get("sin_resumen"):
        return f"**{x['titular']}.** {con_cita(x['hecho'] or 'Resumen no disponible', x['cita'])}"
    return f"**{x['titular']}.** {con_cita(x['hecho'], x['cita'])} {x['implicacion']}"


def markdown(informe):
    lineas = [f"# {informe['titulo']}", "", informe["subtitulo"], ""]
    if informe["esencial"]:
        lineas += ["## Lo esencial del día", ""]
        lineas += [f"- {con_cita(x['frase'], x['cita'])}" for x in informe["esencial"]]
        lineas.append("")
    lineas += ["## Novedades por vicepresidencia", ""]
    for s in informe["secciones"]:
        lineas += [f"### {s['nombre']}", ""]
        if not s["noticias"]:
            lineas += [f"*{s.get('nota') or 'Sin novedades verificables en sus fuentes.'}*", ""]
        for x in s["noticias"]:
            lineas += [_noticia_texto(x), ""]
    if informe["referencias"]:
        lineas += ["## Referencias", ""]
        for r in informe["referencias"]:
            sitio = f" {r['sitio']}" if r["sitio"] else ""
            lineas += [f"{r['autor']} {r['fecha']} *{r['titulo']}*{sitio} {r['url']}", ""]
    return "\n".join(lineas).rstrip() + "\n"


def texto_plano(informe, pie):
    lineas = [informe["titulo"], informe["subtitulo"], ""]
    if informe["esencial"]:
        lineas += ["LO ESENCIAL DEL DÍA"] + [f"- {con_cita(x['frase'], x['cita'])}" for x in informe["esencial"]]
        lineas.append("")
    for s in informe["secciones"]:
        lineas.append(s["nombre"].upper())
        if not s["noticias"]:
            lineas.append(s.get("nota") or "Sin novedades verificables en sus fuentes.")
        for x in s["noticias"]:
            lineas.append(_noticia_texto(x).replace("**", ""))
        lineas.append("")
    if informe["referencias"]:
        lineas += ["REFERENCIAS"] + [apa.referencia_texto(r) for r in informe["referencias"]]
    lineas += ["", pie]
    return "\n".join(lineas)
