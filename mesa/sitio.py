"""La página pública de la mesa: el informe más reciente y el archivo de los anteriores en PDF."""
import shutil
from datetime import date
from html import escape

from . import config
from .texto import fecha_larga

PLANTILLA = """<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="icon" href="mesa.svg" type="image/svg+xml">
<title>Mesa ejecutiva · Informe diario de IA para negocios</title>
<meta name="description" content="Seis vicepresidencias de IA revisan cada mañana fuentes especializadas y resumen las novedades de la inteligencia artificial aplicada a los negocios.">
<style>
  body {{ font-family: Arial, Helvetica, sans-serif; color: #1f2933; background: #f5f7fa; margin: 0; }}
  main {{ max-width: 760px; margin: 0 auto; background: #fff; padding: 32px 28px 48px; }}
  .firma {{ display: inline-block; margin-bottom: 26px; }}
  .firma img {{ display: block; width: auto; height: 30px; }}
  .intro {{ border-left: 4px solid #1f4e79; background: #eef3f8; padding: 12px 16px; margin-bottom: 28px;
           line-height: 1.5; font-size: 14px; }}
  .archivo {{ margin-top: 36px; border-top: 1px solid #d9e2ec; padding-top: 16px; font-size: 14px; }}
  .archivo li {{ margin: 4px 0; }}
  a {{ color: #1f4e79; }}
  footer {{ font-size: 12px; color: #7b8794; margin-top: 28px; }}
</style>
</head>
<body>
<main>
<a class="firma" href="https://juandavidpachonmoya.com/"><img src="jd-linea.svg" width="236" height="30" alt="Juan David Pachón Moya"></a>
<div class="intro">Cada mañana, seis vicepresidencias de IA revisan sus propias fuentes y resumen lo más relevante de
la inteligencia artificial aplicada a los negocios: tecnología, marketing, monetización, rentabilidad, procesos y
gobernanza. El informe llega por correo en PDF, con un máximo de dos páginas y referencias en normas APA.
<a href="https://github.com/Jdpachon9/mesa-ejecutiva">Ver el código</a>.</div>
{cuerpo}
<div class="archivo"><strong>Informes anteriores (PDF)</strong><ul>{archivo}</ul></div>
<footer>Proyecto de Juan David Pachón Moya. Los resúmenes los redacta un modelo de IA y el código verifica que cada
cifra esté en la noticia original; el análisis de cada vicepresidencia es una interpretación, no un dato.</footer>
</main>
</body>
</html>
"""


def construir(cuerpo, carpeta=None, informes=None):
    carpeta = carpeta or config.CARPETA_SITIO
    informes = informes or config.CARPETA_INFORMES
    if carpeta.exists():
        shutil.rmtree(carpeta)
    (carpeta / "informes").mkdir(parents=True)
    pdfs = sorted(informes.glob("*.pdf"), reverse=True)[: config.INFORMES_EN_EL_SITIO]
    elementos = []
    for ruta in pdfs:
        shutil.copy2(ruta, carpeta / "informes" / ruta.name)
        try:
            etiqueta = fecha_larga(date.fromisoformat(ruta.stem), con_dia=True)
        except ValueError:
            etiqueta = ruta.stem
        elementos.append(f'<li><a href="informes/{escape(ruta.name)}">{escape(etiqueta)}</a></li>')
    (carpeta / "index.html").write_text(
        PLANTILLA.format(cuerpo=cuerpo, archivo="\n".join(elementos) or "<li>Aún no hay informes.</li>"),
        encoding="utf-8")
    (carpeta / ".nojekyll").write_text("", encoding="utf-8")
    for nombre in ("mesa.svg", "jd-linea.svg"):      # el ícono de la mesa y la firma de Juan David Pachón Moya
        logo = config.RAIZ / "marca" / nombre
        if logo.exists():
            shutil.copy2(logo, carpeta / nombre)
