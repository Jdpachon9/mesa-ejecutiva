"""La edición diaria: el informe con forma de periódico ejecutivo.

Una sola plantilla sirve para leer en pantalla y para el PDF, que se imprime con Chrome. El contenido no cambia: son
las mismas noticias, citas y referencias en normas APA que arma documento.py. Si Chrome no está disponible o falla,
el informe sale en el formato sencillo de documento.py, para que siempre haya edición.
"""
import base64
import json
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
PORTADA = (1, 0.97, 0.94, 0.91, 0.88, 0.85)   # lo mismo para la primera página, que se ajusta aparte
ULTIMA_PAGINA = 0.38                          # si la última página queda más vacía que esto, se intenta con una menos
CITA = re.compile(r"\([^()]+, \d{4}[a-z]?\)(?=[.!?…])")
REFERENCIA = re.compile(r"^(?P<autor>.*?) (?P<fecha>\(\d{4}[a-z]?(?:, [^)]*)?\)\.) \*(?P<titulo>.+)\* ?(?P<sitio>.*?) ?"
                        r"(?P<url>https?://\S+)$")


# ------------------------------------------------------------------ contenido

def numero_de(fecha, carpeta=None):
    """El número de la edición: cuántos informes había antes de esa fecha, más uno."""
    carpeta = carpeta or config.CARPETA_INFORMES
    return 1 + sum(1 for r in carpeta.glob("????-??-??.md") if r.stem < fecha.isoformat())


def de_informe(informe):
    """La edición a partir del informe recién armado. Es también lo que se guarda en su archivo .json."""
    area = {x["cita"]: s["nombre"] for s in informe["secciones"] for x in s["noticias"]}
    return {
        "fecha": informe["fecha"].isoformat(), "numero": numero_de(informe["fecha"]), "lectura": informe["lectura"],
        "esencial": [{"area": area[x["cita"]], "frase": con_punto(x["frase"]), "cita": x["cita"]}
                     for x in informe["esencial"]],
        "cifras": [{k: x[k] for k in ("valor", "que", "cita")} for x in informe["cifras"]],
        "secciones": [{"nombre": s["nombre"], "nota": "" if s["noticias"] else (s.get("nota") or ""), "noticias": [
            {"titular": x["titular"], "hecho": x["hecho"], "cita": x["cita"], "implicacion": x["implicacion"],
             "claves": x.get("claves") or []} for x in s["noticias"]]} for s in informe["secciones"]],
        "referencias": [{k: r[k] for k in ("autor", "fecha", "titulo", "sitio", "url")} for r in informe["referencias"]],
        **({"montos": informe["montos"]} if informe.get("montos") else {}),
    }


def guardar(e, ruta):
    ruta.write_text(json.dumps(e, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def leer(ruta):
    """La edición guardada en informes/. Las diez primeras, hasta el 27 de diciembre de 2026, solo tienen Markdown."""
    fecha, datos = date.fromisoformat(ruta.stem), ruta.with_suffix(".json")
    if datos.exists():
        return {**json.loads(datos.read_text(encoding="utf-8")), "numero": numero_de(fecha, ruta.parent)}
    e = {"fecha": ruta.stem, "numero": numero_de(fecha, ruta.parent), "lectura": "", "esencial": [], "cifras": [],
         "secciones": [], "referencias": []}
    parte = ""
    for linea in ruta.read_text(encoding="utf-8").splitlines():
        linea = linea.strip()
        if linea.startswith("## "):
            parte = linea[3:]
        elif linea.startswith("### "):
            e["secciones"].append({"nombre": linea[4:], "nota": "", "noticias": []})
        elif not linea:
            continue
        elif linea.startswith("Los montos se convirtieron a pesos"):
            e["montos"] = linea
        elif parte.startswith("Lo esencial") and linea.startswith("- "):
            frase, cita, _ = _separar(linea[2:])
            e["esencial"].append({"area": "", "frase": frase, "cita": cita})
        elif parte.startswith("Referencias"):
            r = REFERENCIA.match(linea)
            if r:
                e["referencias"].append({**r.groupdict(), "url": sin_rastreo(r["url"])})
        elif e["secciones"] and linea.startswith("**"):
            titular, _, resto = linea[2:].partition(".** ")
            hecho, cita, implicacion = _separar(resto)
            e["secciones"][-1]["noticias"].append(
                {"titular": titular, "hecho": hecho, "cita": cita, "implicacion": implicacion, "claves": []})
        elif e["secciones"] and linea.startswith("*"):
            e["secciones"][-1]["nota"] = linea.strip("*")
    area = {x["cita"]: s["nombre"] for s in e["secciones"] for x in s["noticias"]}
    for f in e["esencial"]:
        f["area"] = area.get(f["cita"], "")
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
:root { --tinta: #131314; --gris: #55565a; --linea: #cfcecb; --laca: #ff5533; --laca-texto: #ae3817; --titulo: "STIX Two Text", Georgia, serif; }
* { box-sizing: border-box; }
html { -webkit-text-size-adjust: 100%; }
body { margin: 0; background: #e6e6e3; color: var(--tinta); font: 400 17px/1.47 "Source Sans 3", Arial, sans-serif; }
a { color: inherit; }
h1, h2, h3, p, ul { margin: 0; }
ul { padding: 0; list-style: none; }
.hoja { position: relative; isolation: isolate; max-width: 940px; margin: 28px auto; padding: 38px 56px 44px; background: #fff; }
.agua { position: absolute; inset: 290px 0 0; z-index: -1; opacity: .05; pointer-events: none; background: url("@MARCA@") 50% 0 / min(56%, 380px) auto repeat-y; }
.franja { display: flex; justify-content: space-between; align-items: center; gap: 6px 24px; flex-wrap: wrap; font-size: .94em; }
.franja--alta { padding-bottom: .75em; border-bottom: 3px solid var(--tinta); }
.franja--baja { padding: .45em 0; border: solid var(--tinta); border-width: 1px 0; }
.franja img { display: block; width: auto; height: 25px; }
h1 { padding: .1em 0 .17em; font: 500 clamp(3rem, 11.6vw, 5.9rem)/1 var(--titulo); letter-spacing: -.028em; text-align: center; }
.rotulo { font-size: 1.12em; font-weight: 700; line-height: 1.2; }
.area { color: var(--laca-texto); font-size: .94em; font-weight: 700; line-height: 1.25; }
.j { white-space: nowrap; }

.resumen { padding: 1.25em 0 1.35em; border-bottom: 1px solid var(--tinta); }
.lectura { margin-top: .5em; font: 400 1.32em/1.37 var(--titulo); letter-spacing: -.004em; text-wrap: pretty; }
.resumen ul { display: grid; grid-auto-flow: column; grid-auto-columns: minmax(0, 1fr); margin-top: .8em; }
.lectura + ul { margin-top: 1.25em; padding-top: 1.1em; border-top: 1px solid var(--linea); }
.resumen li { padding: 0 1.15em; }
.resumen li:first-child { padding-left: 0; }
.resumen li:last-child { padding-right: 0; }
.resumen li + li { border-left: 1px solid var(--linea); }
.resumen li p { margin-top: .15em; font: 400 1.04em/1.36 var(--titulo); }

.titular { margin: .16em 0 .34em; font: 600 1.3em/1.17 var(--titulo); letter-spacing: -.008em; text-wrap: balance; }
.implica { padding-left: .8em; border-left: 2px solid var(--laca); }
.implica b { font-weight: 700; }
.texto p + .implica { margin-top: .55em; }
.frente { display: grid; grid-template-columns: minmax(0, 1fr) 13.2em; gap: 0 1.7em; padding: 1.35em 0 1.5em; border-bottom: 1px solid var(--tinta); }
.frente--sola { display: block; }
.principal .titular { margin: .06em 0 .38em; font-weight: 500; font-size: 2.35em; line-height: 1.08; letter-spacing: -.02em; }
.principal .corrido { columns: 2 17em; column-gap: 2.3em; }
.principal .corrido p { orphans: 2; widows: 2; }
.principal .implica { break-inside: avoid; }
.principal .entrada { font: 400 1.08em/1.42 var(--titulo); }
.principal .dos { display: grid; grid-template-columns: 1fr 1fr; gap: 1em 1.7em; margin-top: 1.05em; align-items: start; }
.claves li { position: relative; padding: .42em 0 .46em 1.15em; border-top: 1px solid var(--linea); line-height: 1.34; }
.claves li:first-child { padding-top: 0; border-top: 0; }
.claves li::before { content: ""; position: absolute; left: 1px; top: .9em; width: 7px; height: 7px; border-radius: 50%; background: var(--laca); }
.claves li:first-child::before { top: .48em; }
.cifras { padding-left: 1.7em; border-left: 1px solid var(--linea); }
.cifras li { padding: .8em 0 .85em; border-top: 1px solid var(--linea); }
.cifras h2 + ul > li:first-child { border-top: 0; padding-top: .55em; }
.cifras li:last-child { padding-bottom: 0; }
.cifras b { display: block; font: 400 1.9em/1.06 var(--titulo); font-variant-numeric: lining-nums; letter-spacing: -.018em; }
.cifras b span { font-size: .62em; letter-spacing: 0; white-space: nowrap; }
.cifras p { margin-top: .22em; font-size: .96em; line-height: 1.35; }

.secciones { display: grid; grid-template-columns: 1fr 1fr; gap: 2em 2.3em; padding: 1.6em 0 1.8em; }
.seccion { padding-top: .5em; border-top: 2px solid var(--tinta); }
.seccion > .area { margin-bottom: .5em; font-size: 1em; }
.nota + .nota { margin-top: 1.15em; padding-top: 1em; border-top: 1px solid var(--linea); }
.sin { color: var(--gris); }

.referencias { padding-top: 1em; border-top: 1px solid var(--tinta); font: 400 .9em/1.34 var(--titulo); }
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
.archivo ul { columns: 2 17em; column-gap: 2.3em; }
.archivo li a { display: block; padding: 8px 0; }
.archivo li a:first-letter { text-transform: uppercase; }
:focus-visible { outline: 2px solid var(--laca); outline-offset: 3px; }

@media screen and (max-width: 720px) {
  .hoja { margin: 0; padding: 20px 20px 32px; }
  .archivo { margin-top: 28px; padding: 0 20px; }
  .barra .bajar { padding: 0 15px; }
  .franja--baja { flex-direction: column; gap: 2px; text-align: center; text-wrap: balance; font-size: .88em; }
  .lectura { font-size: 1.24em; }
  .resumen ul, .frente, .secciones, .principal .dos { display: block; }
  .resumen li, .resumen li:first-child, .resumen li:last-child { padding: .75em 0; }
  .resumen li + li { border: 0; border-top: 1px solid var(--linea); }
  .lectura + ul { padding-top: .3em; }
  .principal .titular { font-size: 1.85em; }
  .principal .entrada { font-size: 1.04em; }
  .dos .implica { margin-top: 1em; }
  .cifras { margin-top: 1.7em; padding: 1.1em 0 0; border-left: 0; border-top: 1px solid var(--tinta); }
  .cifras li { display: grid; grid-template-columns: 7.4em 1fr; gap: 0 1em; align-items: baseline; padding: .7em 0; }
  .cifras b { font-size: 1.5em; }
  .cifras b span { display: block; }
  .cifras p { margin: 0; }
  .seccion + .seccion { margin-top: 2em; }
  .sin { margin-top: 1.6em; }
}

@page { size: 8.5in 11in; margin: .55in .7in .68in; @bottom-left { content: "@FOLIO@"; font: 9.5pt "Source Sans 3", Arial, sans-serif; color: #55565a; } @bottom-right { content: counter(page) " de " counter(pages); font: 9.5pt "Source Sans 3", Arial, sans-serif; color: #55565a; } }
@media print {
  body { background: none; }
  .barra, .archivo { display: none; }
  .hoja { max-width: none; margin: 0; padding: 0; background: none; font-size: calc(11pt * var(--escala, 1)); line-height: 1.32; }
  .agua { position: fixed; inset: 0; background-position: 50% 54%; background-size: 3.5in auto; background-repeat: no-repeat; }
  .primera { font-size: calc(1em * var(--primera, 1)); }
  .primera--entera { display: flex; flex-direction: column; min-height: 9.7in; break-after: page; }
  .primera--entera .frente { flex: 1; border-bottom: 0; padding-bottom: 0; }
  .franja img { height: 17pt; }
  .franja--alta { padding-bottom: .55em; border-bottom-width: 2.25pt; }
  .franja--baja { padding: .32em 0; }
  h1 { padding: .05em 0 .15em; font-size: 5.4em; }
  .resumen { padding: 1em 0 1.1em; }
  .lectura { margin-top: .4em; font-size: 1.3em; line-height: 1.32; }
  .resumen ul { margin-top: .55em; } .lectura + ul { margin-top: .85em; padding-top: .8em; }
  .resumen li p { line-height: 1.28; }
  .frente { grid-template-columns: minmax(0, 1fr) 11.6em; gap: 0 1.4em; padding: 1em 0 1.1em; }
  .principal .titular { font-size: 2.15em; }
  .principal .entrada { line-height: 1.32; }
  .principal .dos { gap: 0 1.4em; margin-top: .8em; }
  .titular { margin: .08em 0 .26em; font-size: 1.24em; line-height: 1.14; }
  .claves li { padding: .3em 0 .34em 1.1em; line-height: 1.26; } .claves li::before { top: .72em; width: 4.5pt; height: 4.5pt; } .claves li:first-child::before { top: .42em; }
  .cifras { padding-left: 1.4em; } .cifras li { padding: .6em 0 .65em; } .cifras b { font-size: 1.75em; } .cifras p { line-height: 1.25; }
  .secciones { display: block; columns: 2; column-gap: 2em; column-rule: 1px solid var(--linea); padding: 1.1em 0 .8em; }
  .seccion { padding-top: .32em; border-top-width: 1.5pt; } .seccion + .seccion { margin-top: 1.25em; }
  .seccion > .area { margin-bottom: .35em; break-after: avoid; }
  .nota + .nota { margin-top: .85em; padding-top: .75em; }
  .texto p + .implica { margin-top: .4em; }
  .nota p, .sin { orphans: 3; widows: 3; } .titular, .nota .texto > p:first-child { break-after: avoid; } .titular, .sin { break-inside: avoid; }
  .implica { display: inline-block; width: 100%; vertical-align: top; }
  .sin { margin-top: 1em; }
  .referencias { padding-top: .75em; font-size: .87em; line-height: 1.26; } .referencias h2 { font-size: 1.15em; margin-bottom: .4em; break-after: avoid; }
  .referencias p { padding-bottom: .34em; }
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
<div class="primera{entera}"{primera}>
<header>
<div class="franja franja--alta"><a href="{autor}" target="_blank" rel="noopener"><img src="{logo}" alt="Juan David Pachón Moya" width="196" height="25"></a><span>Edición n.º {numero}</span></div>
<h1>Mesa ejecutiva</h1>
<div class="franja franja--baja"><span>{dia}</span><span>Informe diario de inteligencia artificial para negocios</span></div>
</header>
{portada}
</div>
{cuerpo}
<footer class="pie">Seis agentes de IA leen fuentes especializadas, eligen las noticias y las redactan; un programa verifica que cada cifra esté en la noticia original. La lectura del día y las implicaciones son análisis, no datos. {montos}Proyecto de Juan David Pachón Moya: <a href="{autor}" target="_blank" rel="noopener">juandavidpachonmoya.com</a></footer>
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
    """El texto listo para la página. Los nombres como «GPT-5.5», los montos con su unidad y el año de una cita no se
    parten entre líneas."""
    t = re.sub(r"(US\$|[$€]) (?=\d)", "\\1\u00a0", str(texto or ""))
    t = re.sub(r"(\$\u00a0?\d[\d.,]*) (?=m[ií]ll[oó]n|bill[oó]n|mil )", "\\1\u00a0", t)
    t = re.sub(r"(?<=\d) (?=%)", "\u00a0", t)
    t = re.sub(r"\b(\S{1,11}), (?=\d{4}[a-z]?\))", "\\1,\u00a0", t)
    return re.sub(r"\b[A-Za-z]\w*(?:-\w+)*-\d+(?:\.\d+)*\w*\b", r'<span class="j">\g<0></span>', escape(t))


def _hecho(x):
    return f'<p>{_texto(documento.con_cita(x["hecho"], x["cita"]))}</p>'


def _implicacion(x):
    return f'<p class="implica"><b>Implicación.</b> {_texto(x["implicacion"])}</p>' if x["implicacion"] else ""


def _nota(x):
    return (f'<div class="nota"><h3 class="titular">{_texto(x["titular"])}</h3>'
            f'<div class="texto">{_hecho(x)}{_implicacion(x)}</div></div>')


def _principal(area, x):
    """La noticia que abre la edición: el hecho y, debajo, las claves y lo que implican."""
    if x.get("claves"):
        claves = "".join(f"<li>{_texto(con_punto(k))}</li>" for k in x["claves"])
        texto = f'<div class="entrada">{_hecho(x)}</div><div class="dos"><ul class="claves">{claves}</ul>{_implicacion(x)}</div>'
    else:
        texto = f'<div class="texto corrido">{_hecho(x)}{_implicacion(x)}</div>'
    return (f'<section class="principal"><p class="area">{escape(area)}</p>'
            f'<h2 class="titular">{_texto(x["titular"])}</h2>{texto}</section>')


def _cifra(c):
    """El número en grande; su matiz y su unidad, si los tiene, en un tamaño menor: «menos del», «US$ 14.000», «millones»."""
    m = re.match(r"^((?:[a-záéíóúñ]+\s)*)(.*\d(?:\s?%)?)\s*(.*)$", c["valor"], re.I)
    matiz, numero, unidad = m.groups() if m else ("", c["valor"], "")
    if matiz.strip().isupper() or not matiz:        # «US$» no es un matiz
        matiz, numero = "", matiz + numero
    matiz = f"<span>{escape(matiz.strip().capitalize())}</span> " if matiz else ""
    unidad = f" <span>{escape(unidad)}</span>" if unidad else ""
    return f'<li><b>{matiz}{_texto(numero)}{unidad}</b><p>{_texto(documento.con_cita(c["que"], c["cita"]))}</p></li>'


def _con_claves(e):
    """Las ediciones con la noticia principal desarrollada llevan una primera página propia, que se llena completa."""
    return bool((principal(e)[1] or {}).get("claves"))


def primera_pagina(e):
    """Lo que acompaña a la cabecera: el resumen ejecutivo y la noticia principal, con las cifras del día al lado."""
    abre_s, abre_x = principal(e)
    partes = []
    if e["esencial"]:
        lectura = f'<p class="lectura">{_texto(e["lectura"])}</p>' if e["lectura"] else ""
        puntos = "".join(f'<li><span class="area">{escape(f["area"])}</span>'
                         f'<p>{_texto(documento.con_cita(f["frase"], f["cita"]))}</p></li>' for f in e["esencial"])
        partes.append(f'<section class="resumen"><h2 class="rotulo">Resumen ejecutivo</h2>{lectura}<ul>{puntos}</ul></section>')
    if abre_x:
        cifras = (f'<aside class="cifras"><h2 class="rotulo">Cifras del día</h2>'
                  f'<ul>{"".join(_cifra(c) for c in e["cifras"])}</ul></aside>') if e["cifras"] else ""
        partes.append(f'<div class="frente{"" if cifras else " frente--sola"}">{_principal(abre_s["nombre"], abre_x)}{cifras}</div>')
    return "\n".join(partes)


def cuerpo(e):
    """Las demás noticias, agrupadas por área, y las referencias."""
    _, abre_x = principal(e)
    partes, secciones = [], []
    for s in e["secciones"]:
        notas = "".join(_nota(x) for x in s["noticias"] if x is not abre_x)
        if notas:
            secciones.append(f'<section class="seccion"><h2 class="area">{escape(s["nombre"])}</h2>{notas}</section>')
    calladas = [s["nombre"] for s in e["secciones"] if not s["noticias"]]
    if calladas:
        secciones.append(f'<p class="sin"><b>Sin novedades relevantes en la fecha:</b> {escape(", ".join(calladas))}.</p>')
    if secciones:
        partes.append(f'<div class="secciones">{"".join(secciones)}</div>')
    if e["referencias"]:
        filas = "".join(
            f'<p>{escape(r["autor"])} {escape(r["fecha"])} <i>{escape(r["titulo"])}</i> '
            f'{escape(r["sitio"]) + " " if r["sitio"] else ""}'
            f'<a href="{escape(r["url"])}" target="_blank" rel="noopener">{escape(r["url"])}</a></p>'
            for r in e["referencias"])
        partes.append(f'<section class="referencias"><h2>Referencias</h2><div>{filas}</div></section>')
    return "\n".join(partes)


def pagina(e, raiz=None, barra="", archivo="", cabeza="", escala=1, primera=1):
    """La página completa. `raiz` es la ruta a los archivos del sitio; sin ella todo va incrustado, listo para imprimir.
    `escala` ajusta la letra de todo el documento impreso y `primera`, además, la de su primera página."""
    fecha = date.fromisoformat(e["fecha"])
    dia = fecha_larga(fecha, con_dia=True)
    marca = _svg_en_linea(marca_de_agua()) if raiz is None else f"{raiz}marca-de-agua.svg"
    return PLANTILLA.format(
        fecha=fecha_larga(fecha), dia=escape(dia[0].upper() + dia[1:]), numero=e["numero"], autor=AUTOR,
        descripcion=escape(titular_principal(e) or "Informe diario de inteligencia artificial para negocios"),
        logo=_datos(MARCA / "jd-linea.svg", "image/svg+xml") if raiz is None else f"{raiz}jd-linea.svg",
        letras=_letras(None if raiz is None else f"{raiz}fuentes/"), escala=f' style="--escala:{escala}"' if escala != 1 else "",
        estilos=ESTILOS.replace("@MARCA@", marca).replace("@FOLIO@", f"Mesa ejecutiva, {fecha_larga(fecha)}"),
        entera=" primera--entera" if _con_claves(e) else "", primera=f' style="--primera:{primera}"' if primera != 1 else "",
        portada=primera_pagina(e), cuerpo=cuerpo(e), montos=_texto(e["montos"]) + " " if e.get("montos") else "", barra=barra, archivo=archivo, cabeza=cabeza)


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
                        "--disable-background-networking", "--disable-component-update", "--no-pdf-header-footer", f"--user-data-dir={tmp}/perfil", f"--print-to-pdf={salida}",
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


def llenado(ruta):
    """Qué parte de la última página está ocupada, de 0 a 1, sin contar la marca de agua ni el folio."""
    import pypdfium2
    pdf = pypdfium2.PdfDocument(str(ruta))
    try:
        hoja = pdf[len(pdf) - 1].render(scale=1).to_pil().convert("L")
    finally:
        pdf.close()
    hoja = hoja.crop((0, 0, hoja.width, round(hoja.height * .93)))
    caja = hoja.point(lambda v: 255 if v < 150 else 0).getbbox()
    return caja[3] / hoja.height if caja else 0


def _portada_completa(e, ruta):
    """Si la noticia principal y las cifras del día terminan en la primera página."""
    import pypdfium2
    if not _con_claves(e):
        return True
    abre, juntar = principal(e)[1], lambda t: re.sub(r"\W+", "", t).lower()
    finales = [abre["implicacion"], abre["claves"][-1]] + [c["cita"] for c in e["cifras"][-1:]]
    pdf = pypdfium2.PdfDocument(str(ruta))
    try:
        texto = juntar(pdf[0].get_textpage().get_text_range())
    finally:
        pdf.close()
    return all(juntar(f)[-22:] in texto for f in finales)


def dibujar_edicion(e, ruta, maximo=config.PAGINAS_MAXIMAS):
    """Dibuja el PDF y devuelve las páginas. Primero ajusta la portada, para que la noticia principal quede completa en
    ella; después usa la letra más grande que quepa en `maximo` páginas, entre 11 y 10 puntos. Si la última página queda
    casi vacía, prueba con una menos."""
    for primera in PORTADA:
        paginas = imprimir(pagina(e, primera=primera), ruta)
        if _portada_completa(e, ruta):
            break
    meta = maximo if paginas > maximo else paginas - 1 if paginas > 1 and llenado(ruta) < ULTIMA_PAGINA else 0
    if not meta:
        return paginas

    def con(escala):      # la portada no cambia de tamaño: lo que se reduce en todo el documento se le devuelve
        return imprimir(pagina(e, escala=escala, primera=round(primera / escala, 3)), ruta)
    if con(ESCALAS[-1]) > meta:
        # Ni con la letra más pequeña: si sobraba, quien llama retira una noticia; si faltaba, queda como estaba
        return contar_paginas(ruta) if paginas > maximo else con(1)
    for escala in ESCALAS:
        paginas = con(escala)
        if paginas <= meta:
            break
    return paginas


def dibujar(informe, ruta):
    return dibujar_edicion(de_informe(informe), ruta)


def pdf_del_dia(fecha, secciones, apertura, ruta):
    """(informe, páginas). El PDF de la edición, ajustado al máximo de páginas; si Chrome falla, el formato sencillo."""
    try:
        return documento.ajustar(fecha, secciones, apertura, ruta, dibujar)
    except Exception as error:
        print(f"::warning::La edición no se pudo imprimir con Chrome ({type(error).__name__}: {error}); "
              "sale en el formato sencillo.")
        return documento.ajustar(fecha, secciones, apertura, ruta, documento.pdf_sencillo)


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
    """Lo que la página web necesita saber de una edición: fecha, número, portada, resumen y el titular de cada área."""
    dia, citas = fecha_larga(date.fromisoformat(e["fecha"]), con_dia=True), {f["cita"] for f in e["esencial"]}
    seccion, _ = principal(e)
    return {"fecha": e["fecha"], "numero": e["numero"], "dia": dia, "principal": titular_principal(e),
            "area": seccion["nombre"] if seccion else "", "lectura": e["lectura"],
            "esencial": [[f["area"], f["frase"]] for f in e["esencial"]],
            "noticias": sum(len(s["noticias"]) for s in e["secciones"]),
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
