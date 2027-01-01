"""La página pública de la mesa: la edición del día, el archivo de las anteriores y los datos que lee
juandavidpachonmoya.com para mostrar el informe.

Todo se arma a partir de informes/, así que la página se puede rehacer sin redactar ni enviar nada:
python -m mesa.sitio
"""
import json
import shutil
from datetime import date
from html import escape

from . import config, edicion
from .texto import fecha_larga

# Lo que el navegador acepta en cada edición: estilos, letras e imágenes del proyecto, y ningún programa. La dirección va
# escrita porque juandavidpachonmoya.com/mesa muestra las ediciones en un marco, y allí «'self'» es el otro sitio.
SITIO = "https://jdpachon9.github.io"
POLITICA = (f"default-src 'none'; style-src 'unsafe-inline'; img-src 'self' {SITIO}; font-src 'self' {SITIO}; "
            f"base-uri 'self' {SITIO}; form-action 'none'")


def _barra(e, raiz):
    return (f'<nav class="barra"><a href="{edicion.AUTOR}">← juandavidpachonmoya.com</a>'
            f'<a class="bajar" href="{raiz}informes/{e["fecha"]}.pdf">Descargar PDF</a></nav>\n')


def _archivo(ediciones, actual, raiz):
    filas = "".join(
        f'<li><a href="{raiz}ediciones/{x["fecha"]}.html">{escape(fecha_larga(date.fromisoformat(x["fecha"]), con_dia=True))}'
        "</a></li>" for x in ediciones if x is not actual)
    return f'<nav class="archivo"><h2>Otras ediciones</h2><ul>{filas}</ul></nav>\n' if filas else ""


def _pagina(e, ediciones, raiz):
    cabeza = (f'<meta http-equiv="Content-Security-Policy" content="{POLITICA}">\n'
              '<meta name="referrer" content="strict-origin-when-cross-origin">\n'
              f'<link rel="icon" href="{raiz}mesa.svg" type="image/svg+xml">\n'
              f'<link rel="canonical" href="{edicion.PAGINA}">\n'
              f'<meta property="og:title" content="Mesa ejecutiva, {fecha_larga(date.fromisoformat(e["fecha"]))}">\n'
              f'<meta property="og:image" content="https://jdpachon9.github.io/mesa-ejecutiva/compartir.jpg">\n')
    return edicion.pagina(e, raiz, _barra(e, raiz), _archivo(ediciones, e, raiz), cabeza)


def construir(carpeta=None, informes=None):
    """Arma la carpeta del sitio y devuelve cuántas ediciones tiene."""
    carpeta, informes = carpeta or config.CARPETA_SITIO, informes or config.CARPETA_INFORMES
    if carpeta.exists():
        shutil.rmtree(carpeta)
    for nombre in ("ediciones", "informes", "fuentes"):
        (carpeta / nombre).mkdir(parents=True)
    (carpeta / ".nojekyll").write_text("", encoding="utf-8")
    for nombre in ("mesa.svg", "jd-linea.svg"):
        shutil.copy2(edicion.MARCA / nombre, carpeta / nombre)
    (carpeta / "marca-de-agua.svg").write_text(edicion.marca_de_agua(), encoding="utf-8")
    for letra in (edicion.MARCA / "fuentes").iterdir():
        shutil.copy2(letra, carpeta / "fuentes" / letra.name)

    ediciones = [edicion.leer(r) for r in sorted(informes.glob("????-??-??.md"), reverse=True)
                 if r.with_suffix(".pdf").exists()]
    for e in ediciones:
        shutil.copy2(informes / f"{e['fecha']}.pdf", carpeta / "informes")
        (carpeta / "ediciones" / f"{e['fecha']}.html").write_text(_pagina(e, ediciones, "../"), encoding="utf-8")
    recientes = ediciones[: edicion.RECIENTES]
    for e in recientes:
        edicion.portada(informes / f"{e['fecha']}.pdf", carpeta / "ediciones" / f"{e['fecha']}.webp")
        edicion.portada(informes / f"{e['fecha']}.pdf", carpeta / "ediciones" / f"{e['fecha']}-mini.webp", 420)
    if ediciones:
        shutil.copy2(carpeta / "ediciones" / f"{ediciones[0]['fecha']}.webp", carpeta / "portada.webp")
        edicion.compartir(informes / f"{ediciones[0]['fecha']}.pdf", carpeta / "compartir.jpg")
        (carpeta / "index.html").write_text(_pagina(ediciones[0], ediciones, ""), encoding="utf-8")

    def guardar(nombre, datos):
        (carpeta / nombre).write_text(json.dumps(datos, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    guardar("ediciones.json", [edicion.ficha(e) for e in recientes])
    guardar("archivo.json", [[e["fecha"], e["numero"], edicion.titular_principal(e)] for e in ediciones])
    return len(ediciones)


if __name__ == "__main__":
    print(f"Página lista: {construir()} ediciones.")
