"""La edición diaria: el informe con forma de periódico ejecutivo.

Una sola plantilla sirve para leer en pantalla y para el PDF, que se imprime con Chrome. El contenido no cambia: son
las mismas noticias, citas y referencias en normas APA que arma documento.py. Si Chrome no está disponible o falla,
el informe sale en el formato clásico de documento.py, para que el correo de la mañana nunca se detenga.
"""
import base64
import os
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import date
from html import escape
from pathlib import Path

from . import config, documento
from .texto import con_punto, fecha_larga, sin_rastreo

MARCA = config.RAIZ / "marca"
AUTOR = "https://juandavidpachonmoya.com/"
PAGINA = AUTOR + "mesa/"          # donde se lee el informe; esta carpeta entrega las ediciones y los datos
RECIENTES = 10                       # ediciones con portada en imagen
LETRAS = [("STIX Two Text", "stix-two-text-400", 400, "normal"), ("STIX Two Text", "stix-two-text-500", 500, "normal"),
          ("STIX Two Text", "stix-two-text-600", 600, "normal"), ("STIX Two Text", "stix-two-text-cursiva-400", 400, "italic"),
          ("Source Sans 3", "source-sans-3-400", 400, "normal"), ("Source Sans 3", "source-sans-3-700", 700, "normal")]
ESCALAS = (0.98, 0.96, 0.94, 0.92, 0.91)      # de 11 puntos hacia abajo; nunca menos de 10
CITA = re.compile(r"\([^()]+, \d{4}[a-z]?\)(?=[.!?…])")
REFERENCIA = re.compile(r"^(?P<autor>.*?) (?P<fecha>\(\d{4}[a-z]?(?:, [^)]*)?\)\.) \*(?P<titulo>.+)\* ?(?P<sitio>.*?) ?"
                        r"(?P<url>https?://\S+)$")


# ------------------------------------------------------------------ contenido

def numero_de(fecha, carpeta=None):
    """El número de la edición: cuántos informes había antes de esa fecha, más uno."""
    carpeta = carpeta or config.CARPETA_INFORMES
    return 1 + sum(1 for r in carpeta.glob("????-??-??.md") if r.stem < fecha.isoformat())


def de_informe(informe):
    """La edición a partir del informe recién armado."""
    return {
        "fecha": informe["fecha"].isoformat(), "numero": numero_de(informe["fecha"]),
        "esencial": [{"frase": con_punto(x["frase"]), "cita": x["cita"]} for x in informe["esencial"]],
        "secciones": [{"nombre": s["nombre"], "nota": "" if s["noticias"] else (s.get("nota") or ""), "noticias": [
            {"titular": x["titular"], "hecho": x["hecho"], "cita": x["cita"], "implicacion": x["implicacion"]}
            for x in s["noticias"]]} for s in informe["secciones"]],
        "referencias": [{k: r[k] for k in ("autor", "fecha", "titulo", "sitio", "url")} for r in informe["referencias"]],
    }


def leer(ruta):
    """La edición a partir del archivo en Markdown, que es la copia permanente de cada informe."""
    fecha = date.fromisoformat(ruta.stem)
    e = {"fecha": ruta.stem, "numero": numero_de(fecha, ruta.parent), "esencial": [], "secciones": [], "referencias": []}
    parte = ""
    for linea in ruta.read_text(encoding="utf-8").splitlines():
        linea = linea.strip()
        if linea.startswith("## "):
            parte = linea[3:]
        elif linea.startswith("### "):
            e["secciones"].append({"nombre": linea[4:], "nota": "", "noticias": []})
        elif not linea:
            continue
        elif parte.startswith("Lo esencial") and linea.startswith("- "):
            frase, cita, _ = _separar(linea[2:])
            e["esencial"].append({"frase": frase, "cita": cita})
        elif parte.startswith("Referencias"):
            r = REFERENCIA.match(linea)
            if r:
                e["referencias"].append({**r.groupdict(), "url": sin_rastreo(r["url"])})
        elif e["secciones"] and linea.startswith("**"):
            titular, _, resto = linea[2:].partition(".** ")
            hecho, cita, implicacion = _separar(resto)
            e["secciones"][-1]["noticias"].append(
                {"titular": titular, "hecho": hecho, "cita": cita, "implicacion": implicacion})
        elif e["secciones"] and linea.startswith("*"):
            e["secciones"][-1]["nota"] = linea.strip("*")
    return e


def _separar(texto):
    """«Hecho (Autor, 2026). Implicación.» -> («Hecho.», «(Autor, 2026)», «Implicación.»)"""
    m = CITA.search(texto)
    if not m:
        return texto, "", ""
    fin = texto[m.end()]
    return texto[:m.start()].rstrip() + fin, m.group(0), texto[m.end() + 1:].strip()


def principal(e):
    """(sección, noticia) que abre la edición: la primera que destacó el editor o, si no hay, la primera del informe."""
    todas = [(s, x) for s in e["secciones"] for x in s["noticias"]]
    citas = [f["cita"] for f in e["esencial"]]
    for cita in citas:
        for s, x in todas:
            if x["cita"] == cita:
                return s, x
    return todas[0] if todas else (None, None)


# ------------------------------------------------------------------ plantilla

ESTILOS = """
:root { --tinta: #131314; --gris: #55565a; --linea: #cfcecb; --laca: #ff5533; --laca-texto: #ae3817; }
* { box-sizing: border-box; }
html { -webkit-text-size-adjust: 100%; }
body { margin: 0; background: #e6e6e3; color: var(--tinta); font: 400 17px/1.45 "Source Sans 3", Arial, sans-serif; }
a { color: inherit; }
h1, h2, h3, p, ul { margin: 0; }
.hoja { position: relative; isolation: isolate; max-width: 940px; margin: 28px auto; padding: 38px 56px 44px; background: #fff; }
.agua { position: absolute; inset: 290px 0 0; z-index: -1; opacity: .05; pointer-events: none; background: url("@MARCA@") 50% 0 / min(56%, 380px) auto repeat-y; }
.franja { display: flex; justify-content: space-between; align-items: center; gap: 6px 24px; flex-wrap: wrap; font-size: .94em; }
.franja--alta { padding-bottom: .75em; border-bottom: 3px solid var(--tinta); }
.franja--baja { padding: .45em 0; border: solid var(--tinta); border-width: 1px 0; }
.franja img { display: block; width: auto; height: 25px; }
h1, .titular, .resumen p, .referencias { font-family: "STIX Two Text", Georgia, serif; }
h1 { padding: .1em 0 .17em; font-weight: 500; font-size: clamp(3rem, 11.6vw, 5.9rem); line-height: 1; letter-spacing: -.028em; text-align: center; }
.area { color: var(--laca-texto); font-size: .94em; font-weight: 700; line-height: 1.25; }
.resumen { padding: 1.15em 0 1.25em; border-bottom: 1px solid var(--tinta); }
.resumen h2 { font-size: 1.12em; line-height: 1.2; margin-bottom: .7em; }
.resumen ul { display: grid; grid-auto-flow: column; grid-auto-columns: minmax(0, 1fr); padding: 0; list-style: none; }
.resumen li { padding: 0 1.15em; }
.resumen li:first-child { padding-left: 0; }
.resumen li:last-child { padding-right: 0; }
.resumen li + li { border-left: 1px solid var(--linea); }
.resumen li p { margin-top: .15em; font-size: 1.04em; line-height: 1.34; }
.titular { margin: .16em 0 .34em; font-weight: 600; font-size: 1.3em; line-height: 1.17; letter-spacing: -.008em; text-wrap: balance; }
.implica { padding-left: .8em; border-left: 2px solid var(--laca); }
.implica b { font-weight: 700; }
.principal { padding: 1.35em 0 1.5em; border-bottom: 1px solid var(--tinta); }
.principal .titular { margin: .06em 0 .34em; font-weight: 500; font-size: 2.35em; line-height: 1.08; letter-spacing: -.02em; }
.texto p + .implica { margin-top: .55em; }
.principal .texto { columns: 2 17em; column-gap: 2.3em; }
.principal .texto p { orphans: 2; widows: 2; }
.principal .implica { break-inside: avoid; }
.notas { display: grid; grid-template-columns: 1fr 1fr; gap: 1.7em 2.3em; padding: 1.45em 0 1.6em; }
.sin { color: var(--gris); }
@media screen and (min-width: 721px) { .notas > :last-child:nth-child(odd) { grid-column: 1 / -1; } .notas > :last-child:nth-child(odd) .texto { columns: 2; column-gap: 2.3em; } }
.j { white-space: nowrap; }
.referencias { padding-top: 1em; border-top: 1px solid var(--tinta); font-size: .9em; line-height: 1.34; }
.referencias h2 { margin-bottom: .55em; font: 700 1.24em/1.2 "Source Sans 3", Arial, sans-serif; }
.referencias div { columns: 2 17em; column-gap: 2.5em; }
.referencias p { break-inside: avoid; padding: 0 0 .5em 1.6em; text-indent: -1.6em; overflow-wrap: anywhere; }
.referencias a { text-decoration: none; }
.pie { margin-top: 1em; padding-top: .7em; border-top: 1px solid var(--linea); color: var(--gris); font-size: .86em; line-height: 1.4; }
.barra { position: sticky; top: 0; z-index: 5; display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 4px 12px; padding: 8px max(20px, calc(50% - 470px)); background: #0b0b0c; color: #fff; }
.barra a { display: inline-flex; align-items: center; min-height: 44px; text-decoration: none; }
.barra a:hover { text-decoration: underline; text-underline-offset: 4px; }
.barra .bajar { padding: 0 20px; background: #fff; color: #0b0b0c; font-weight: 700; }
.archivo { max-width: 940px; margin: 0 auto 48px; padding: 0 56px; }
.archivo h2 { margin-bottom: .4em; font-size: 1.12em; }
.archivo ul { columns: 2 17em; column-gap: 2.3em; padding: 0; list-style: none; }
.archivo li a { display: block; padding: 8px 0; }
.archivo li a:first-letter { text-transform: uppercase; }
:focus-visible { outline: 2px solid var(--laca); outline-offset: 3px; }
@media screen and (max-width: 720px) {
  .hoja { margin: 0; padding: 20px 20px 32px; }
  .archivo { margin-top: 28px; padding: 0 20px; }
  .barra .bajar { padding: 0 15px; }
  .franja--baja { flex-direction: column; gap: 2px; text-align: center; text-wrap: balance; font-size: .88em; }
  .resumen ul, .notas { display: block; }
  .resumen li, .resumen li:first-child, .resumen li:last-child { padding: .7em 0; }
  .resumen li + li { border: 0; border-top: 1px solid var(--linea); }
  .principal .titular { font-size: 1.85em; }
  .notas > * + * { margin-top: 1.5em; padding-top: 1.3em; border-top: 1px solid var(--linea); }
}
@page { size: 8.5in 11in; margin: .55in .7in .68in; @bottom-left { content: "@FOLIO@"; font: 9.5pt "Source Sans 3", Arial, sans-serif; color: #55565a; } @bottom-right { content: counter(page); font: 9.5pt "Source Sans 3", Arial, sans-serif; color: #55565a; } }
@media print {
  body { background: none; }
  .barra, .archivo { display: none; }
  .hoja { max-width: none; margin: 0; padding: 0; background: none; font-size: calc(11pt * var(--escala, 1)); line-height: 1.3; }
  .agua { position: fixed; inset: 0; background-position: 50% 54%; background-size: 3.5in auto; background-repeat: no-repeat; }
  .franja img { height: 17pt; }
  .franja--alta { padding-bottom: .55em; border-bottom-width: 2.25pt; }
  .franja--baja { padding: .32em 0; }
  h1 { padding: .05em 0 .15em; font-size: 5.4em; }
  .resumen { padding: .9em 0 1em; } .resumen h2 { margin-bottom: .45em; } .resumen li p { line-height: 1.26; }
  .principal { padding: .9em 0 1em; } .principal .titular { font-size: 2.1em; }
  .titular { margin: .08em 0 .24em; font-size: 1.24em; line-height: 1.14; }
  .notas { display: block; columns: 2; column-gap: 2em; column-rule: 1px solid var(--linea); padding: .95em 0 .55em; }
  .nota { padding-bottom: 1em; } .texto p + .implica { margin-top: .38em; }
  .nota p, .sin { orphans: 3; widows: 3; } .nota .area, .titular { break-after: avoid; } .titular, .sin { break-inside: avoid; } .implica { display: inline-block; width: 100%; vertical-align: top; }
  .referencias { padding-top: .75em; font-size: .87em; line-height: 1.24; } .referencias h2 { font-size: 1.15em; margin-bottom: .4em; break-after: avoid; }
  .referencias p { padding-bottom: .32em; }
  .pie { margin-top: .5em; padding-top: .5em; font-size: .82em; line-height: 1.3; break-inside: avoid; }
}
"""

PLANTILLA = """<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Mesa ejecutiva, {fecha}</title>
<meta name="description" content="{descripcion}">
{cabeza}<style>{letras}{estilos}</style>
</head>
<body>
{barra}<article class="hoja"{escala}>
<div class="agua" aria-hidden="true"></div>
<header>
<div class="franja franja--alta"><a href="{autor}" target="_blank" rel="noopener"><img src="{logo}" alt="Juan David Pachón Moya" width="196" height="25"></a><span>Edición n.º {numero}</span></div>
<h1>Mesa ejecutiva</h1>
<div class="franja franja--baja"><span>{dia}</span><span>Informe diario de inteligencia artificial para negocios</span></div>
</header>
{cuerpo}
<footer class="pie">Seis agentes de IA revisan fuentes especializadas y un modelo redacta los resúmenes; un programa verifica que cada cifra esté en la noticia original. La implicación es el análisis de cada área, no un dato. Proyecto de Juan David Pachón Moya: <a href="{autor}" target="_blank" rel="noopener">juandavidpachonmoya.com</a></footer>
</article>
{archivo}</body>
</html>
"""


def _datos(ruta, tipo):
    return f"data:{tipo};base64," + base64.b64encode(ruta.read_bytes()).decode()


def _letras(origen):
    """Las letras de la edición: incrustadas en el PDF (origen None) o como archivos junto a la página."""
    reglas = []
    for familia, archivo, peso, estilo in LETRAS:
        url = f"{origen}{archivo}.woff2" if origen else _datos(MARCA / "fuentes" / f"{archivo}.woff2", "font/woff2")
        reglas.append(f'@font-face {{ font-family: "{familia}"; src: url("{url}") format("woff2"); '
                      f"font-weight: {peso}; font-style: {estilo}; font-display: block; }}")
    return "\n".join(reglas) + "\n"


def _texto(texto):
    """El texto listo para la página. Los nombres como «GPT-5.5» y las cifras con su signo no se parten entre líneas."""
    t = re.sub(r"(US\$|[$€]) (?=\d)", "\\1\u00a0", str(texto or ""))
    t = re.sub(r"(?<=\d) (?=%)", "\u00a0", t)
    return re.sub(r"\b[A-Za-z]\w*(?:-\w+)*-\d+(?:\.\d+)*\w*\b", r'<span class="j">\g<0></span>', escape(t))


def _noticia(seccion, x, clase="nota"):
    implica = f'<p class="implica"><b>Implicación.</b> {_texto(x["implicacion"])}</p>' if x["implicacion"] else ""
    return (f'<section class="{clase}"><p class="area">{escape(seccion["nombre"])}</p>'
            f'<h2 class="titular">{_texto(x["titular"])}</h2>'
            f'<div class="texto"><p>{_texto(documento.con_cita(x["hecho"], x["cita"]))}</p>{implica}</div></section>')


def cuerpo(e):
    """Resumen ejecutivo, noticia principal, las demás noticias en dos columnas y las referencias."""
    area_de = {x["cita"]: s["nombre"] for s in e["secciones"] for x in s["noticias"]}
    abre_s, abre_x = principal(e)
    partes = []
    if e["esencial"]:
        puntos = "".join(f'<li><span class="area">{escape(area_de.get(f["cita"], ""))}</span>'
                         f'<p>{_texto(documento.con_cita(f["frase"], f["cita"]))}</p></li>' for f in e["esencial"])
        partes.append(f'<section class="resumen"><h2>Resumen ejecutivo</h2><ul>{puntos}</ul></section>')
    if abre_x:
        partes.append(_noticia(abre_s, abre_x, "principal"))
    notas = [_noticia(s, x) for s in e["secciones"] for x in s["noticias"] if x is not abre_x]
    calladas = [s["nombre"] for s in e["secciones"] if not s["noticias"]]
    if calladas:
        notas.append(f'<p class="sin"><b>Sin novedades relevantes en la fecha:</b> {escape(", ".join(calladas))}.</p>')
    if notas:
        partes.append(f'<div class="notas">{"".join(notas)}</div>')
    if e["referencias"]:
        filas = "".join(
            f'<p>{escape(r["autor"])} {escape(r["fecha"])} <i>{escape(r["titulo"])}</i> '
            f'{escape(r["sitio"]) + " " if r["sitio"] else ""}'
            f'<a href="{escape(r["url"])}" target="_blank" rel="noopener">{escape(r["url"])}</a></p>'
            for r in e["referencias"])
        partes.append(f'<section class="referencias"><h2>Referencias</h2><div>{filas}</div></section>')
    return "\n".join(partes)


def pagina(e, raiz=None, barra="", archivo="", cabeza="", escala=1):
    """La página completa. `raiz` es la ruta a los archivos del sitio; sin ella todo va incrustado, listo para imprimir."""
    fecha = date.fromisoformat(e["fecha"])
    dia = fecha_larga(fecha, con_dia=True)
    marca = _svg_en_linea(marca_de_agua()) if raiz is None else f"{raiz}marca-de-agua.svg"
    return PLANTILLA.format(
        fecha=fecha_larga(fecha), dia=escape(dia[0].upper() + dia[1:]), numero=e["numero"], autor=AUTOR,
        descripcion=escape(titular_principal(e) or "Informe diario de inteligencia artificial para negocios"),
        logo=_datos(MARCA / "jd-linea.svg", "image/svg+xml") if raiz is None else f"{raiz}jd-linea.svg",
        letras=_letras(None if raiz is None else f"{raiz}fuentes/"), escala=f' style="--escala:{escala}"' if escala != 1 else "",
        estilos=ESTILOS.replace("@MARCA@", marca).replace("@FOLIO@", f"Mesa ejecutiva, {fecha_larga(fecha)}"),
        cuerpo=cuerpo(e), barra=barra, archivo=archivo, cabeza=cabeza)


def marca_de_agua():
    """El logo con aire arriba y abajo, para que en pantalla se repita espaciado a lo largo de la página."""
    logo = (MARCA / "jd-marca-negra.svg").read_text(encoding="utf-8")
    return re.sub(r'viewBox="[^"]*" width="[^"]*" height="[^"]*"', 'viewBox="-0.5 -20.5 58.143 101" width="58.143" height="101"',
                  logo, count=1)


def _svg_en_linea(texto):
    return "data:image/svg+xml;base64," + base64.b64encode(texto.encode()).decode()


# ------------------------------------------------------------------ PDF

class SinNavegador(RuntimeError):
    pass


def navegador():
    """La ruta de Chrome. En GitHub Actions viene instalado; en un computador se puede indicar con CHROME."""
    for nombre in (os.environ.get("CHROME"), "google-chrome", "google-chrome-stable", "chromium", "chromium-browser"):
        ruta = shutil.which(nombre) if nombre else None
        if ruta:
            return ruta
    return None


def imprimir(html, ruta):
    """Imprime la página en PDF con Chrome y devuelve cuántas páginas tiene."""
    chrome = navegador()
    if not chrome:
        raise SinNavegador("no hay un Chrome disponible")
    with tempfile.TemporaryDirectory() as tmp:
        origen, salida = Path(tmp) / "edicion.html", Path(tmp) / "edicion.pdf"
        origen.write_text(html, encoding="utf-8")
        subprocess.run([chrome, "--headless=new", "--no-sandbox", "--disable-gpu", "--no-first-run",
                        "--no-pdf-header-footer", f"--user-data-dir={tmp}/perfil", f"--print-to-pdf={salida}",
                        origen.as_uri()], check=True, timeout=90, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if not salida.exists() or salida.stat().st_size < 2000:
            raise RuntimeError("Chrome no generó el PDF")
        shutil.copyfile(salida, ruta)
    return contar_paginas(ruta)


def contar_paginas(ruta):
    import pypdfium2
    pdf = pypdfium2.PdfDocument(str(ruta))
    try:
        return len(pdf)
    finally:
        pdf.close()


def dibujar_edicion(e, ruta, maximo=config.PAGINAS_MAXIMAS):
    """Dibuja el PDF con la letra más grande que quepa en dos páginas, entre 11 y 10 puntos. Devuelve las páginas."""
    paginas = imprimir(pagina(e), ruta)
    if paginas <= maximo:
        return paginas
    paginas = imprimir(pagina(e, escala=ESCALAS[-1]), ruta)
    if paginas > maximo:
        return paginas                      # ni así cabe: quien llama retira una noticia
    for escala in ESCALAS:
        paginas = imprimir(pagina(e, escala=escala), ruta)
        if paginas <= maximo:
            break
    return paginas


def dibujar(informe, ruta):
    return dibujar_edicion(de_informe(informe), ruta)


def pdf_del_dia(fecha, secciones, esencial, ruta, notas=None):
    """El PDF de la edición, ajustado a dos páginas. Si Chrome falla, el informe sale en el formato clásico."""
    try:
        return documento.pdf_ajustado(fecha, secciones, esencial, ruta, notas, dibujar=dibujar)
    except Exception as error:
        print(f"La edición diaria no se pudo imprimir ({type(error).__name__}: {error}); sale en el formato clásico.")
        return documento.pdf_ajustado(fecha, secciones, esencial, ruta, notas)


def _primera_pagina(ruta_pdf, ancho):
    import pypdfium2
    pdf = pypdfium2.PdfDocument(str(ruta_pdf))
    try:
        hoja = pdf[0]
        return hoja.render(scale=ancho / hoja.get_width()).to_pil().convert("RGB")
    finally:
        pdf.close()


def portada(ruta_pdf, ruta_imagen, ancho=1020):
    """La primera página como imagen, para mostrar la portada en la página web."""
    _primera_pagina(ruta_pdf, ancho).save(ruta_imagen, quality=78, method=6)


def compartir(ruta_pdf, ruta_imagen):
    """La cabecera y el resumen del día en 1200 × 630: la imagen que aparece al compartir el enlace."""
    _primera_pagina(ruta_pdf, 1200).crop((0, 24, 1200, 654)).save(ruta_imagen, quality=88)


def ficha(e):
    """Lo que la página web necesita saber de una edición: fecha, número, portada y el titular de cada área."""
    dia = fecha_larga(date.fromisoformat(e["fecha"]), con_dia=True)
    citas = {f["cita"] for f in e["esencial"]}
    return {"fecha": e["fecha"], "numero": e["numero"], "dia": dia, "principal": titular_principal(e),
            "pagina": f"ediciones/{e['fecha']}.html", "pdf": f"informes/{e['fecha']}.pdf",
            "portada": f"ediciones/{e['fecha']}.webp", "miniatura": f"ediciones/{e['fecha']}-mini.webp",
            "areas": [[s["nombre"], s["noticias"][0]["titular"] if s["noticias"] else "",
                       int(any(x["cita"] in citas for x in s["noticias"]))] for s in e["secciones"]]}


def titular_principal(e):
    _, x = principal(e)
    return x["titular"] if x else ""


if __name__ == "__main__":
    # Vuelve a imprimir ediciones ya publicadas, sin cambiar su contenido: python -m mesa.edicion 2026-12-26 2026-12-27
    for archivo in sorted(config.CARPETA_INFORMES.glob("????-??-??.md")):
        if archivo.stem in sys.argv[1:] or "todas" in sys.argv[1:]:
            print(archivo.stem, dibujar_edicion(leer(archivo), archivo.with_suffix(".pdf")), "páginas")
