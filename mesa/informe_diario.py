"""El informe diario de la mesa ejecutiva.

1. Cada vicepresidencia lee sus fuentes y se queda con las noticias de IA recientes que no han salido antes.
2. Gemini escoge hasta dos por vicepresidencia y las resume; el código comprueba identificadores y cifras.
3. El editor escribe «Lo esencial del día».
4. Se arma la edición en PDF (máximo dos páginas), se guarda en informes/, se envía por correo y se actualiza la página.

Uso: python -m mesa.informe_diario
Variables: GEMINI_API_KEY, GMAIL_USUARIO, GMAIL_CLAVE_APP y, opcionales, CORREO_DESTINO y MESA_REHACER=true.
Códigos de salida: 0 enviado; 3 informe guardado pero sin correo configurado; 4 el correo falló.
"""
import json
import os
import sys
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from . import config, correo, documento, edicion, noticias, redaccion, sitio
from .fuentes import VICEPRESIDENCIAS
from .llm import Gemini, costo_usd
from .texto import fecha_larga


def cargar_estado(ruta=None):
    ruta = ruta or config.ARCHIVO_ESTADO
    try:
        datos = json.loads(ruta.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        datos = {}
    return datos.get("publicadas", [])


def guardar_estado(publicadas, incluidas, hoy, ruta=None):
    ruta = ruta or config.ARCHIVO_ESTADO
    limite = (hoy - timedelta(days=config.DIAS_SIN_REPETIR)).isoformat()
    vigentes = [p for p in publicadas if p.get("fecha", "") >= limite]
    vigentes += [{"enlace": x["enlace"], "titulo": x["titulo"], "fecha": hoy.isoformat()} for x in incluidas]
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps({"publicadas": vigentes}, ensure_ascii=False, indent=1), encoding="utf-8")


def _nota_vacia(candidatas):
    if not candidatas:
        return "Sus fuentes no publicaron novedades sobre IA en las últimas 72 horas."
    return "Sus fuentes no trajeron hoy novedades relevantes para esta área."


def principal(entorno=None, bajar=noticias.descargar, modelo=None, smtp=None, ahora=None):
    entorno = os.environ if entorno is None else entorno
    ahora = ahora or datetime.now(ZoneInfo(config.ZONA))
    hoy = ahora.date()
    config.CARPETA_INFORMES.mkdir(parents=True, exist_ok=True)
    ruta_pdf = config.CARPETA_INFORMES / f"{hoy.isoformat()}.pdf"
    ruta_html = config.CARPETA_INFORMES / f"{hoy.isoformat()}.html"

    if ruta_pdf.exists() and (entorno.get("MESA_REHACER") or "").lower() != "true":
        print(f"El informe del {hoy} ya existe; no se envía de nuevo.")
        sitio.construir()
        return 0

    publicadas = cargar_estado()
    previas = {"enlaces": {p["enlace"] for p in publicadas}, "titulos": [p["titulo"] for p in publicadas]}
    if modelo is None and entorno.get("GEMINI_API_KEY"):
        modelo = Gemini(entorno["GEMINI_API_KEY"])
    robots = noticias.Robots(bajar)

    secciones, vistas, registro, fallas_del_modelo = [], [], [], 0
    for vp in VICEPRESIDENCIAS:
        candidatas, fuentes = noticias.candidatas(vp, ahora, previas, bajar, vistas)
        registro += [{**f, "vp": vp["nombre"]} for f in fuentes]
        candidatas = [noticias.completar_texto(c, robots, bajar) for c in candidatas]
        if modelo is not None:
            elegidas, problemas, fallo = redaccion.seleccionar(modelo, vp, candidatas)
        else:
            elegidas, problemas, fallo = [], "sin modelo", True
        if fallo and candidatas:
            fallas_del_modelo += 1
            elegidas = redaccion.respaldo(candidatas)
        elif not elegidas and candidatas and problemas:
            # El modelo respondió, pero nada pasó la verificación: mejor los titulares originales que nada
            elegidas = redaccion.respaldo(candidatas)
        for x in elegidas:
            x["vp"] = vp["nombre"]
        vistas += elegidas
        secciones.append({"clave": vp["clave"], "nombre": vp["nombre"], "noticias": elegidas,
                          "nota": "" if elegidas else _nota_vacia(candidatas)})
        print(f"{vp['nombre']}: {len(candidatas)} candidatas, {len(elegidas)} en el informe"
              + (f" ({problemas})" if problemas else ""))

    resumidas = [x for s in secciones for x in s["noticias"] if not x.get("sin_resumen")]
    esencial = redaccion.esencial(modelo, resumidas) if modelo is not None else []

    informe, paginas = edicion.pdf_del_dia(hoy, secciones, esencial, ruta_pdf)
    incluidas = [x for s in informe["secciones"] for x in s["noticias"]]
    ruta_html.write_text(documento.cuerpo_html(informe), encoding="utf-8")
    (config.CARPETA_INFORMES / f"{hoy.isoformat()}.md").write_text(documento.markdown(informe), encoding="utf-8")
    guardar_estado(publicadas, incluidas, hoy)
    try:
        sitio.construir()
    except Exception as error:      # el correo sale aunque la página no se haya podido actualizar
        print(f"::warning::La página no se actualizó: {type(error).__name__}: {error}")

    ok = sum(1 for f in registro if f["ok"])
    pie = (f"Fuentes consultadas hoy: {ok} de {len(registro)} respondieron. El PDF adjunto tiene {paginas} "
           f"página{'s' if paginas != 1 else ''}. El informe en línea y las ediciones anteriores: {edicion.PAGINA}")
    if fallas_del_modelo:
        pie += (f" En {fallas_del_modelo} área(s) el modelo no respondió y se incluyen los titulares originales "
                "sin resumen.")
    uso = modelo.uso if isinstance(getattr(modelo, "uso", None), dict) else {}
    (config.ARCHIVO_ESTADO.parent / "ultima_ejecucion.json").write_text(json.dumps({
        "fecha": hoy.isoformat(), "paginas": paginas, "noticias": len(incluidas), "fuentes": registro,
        "consultas_al_modelo": uso.get("consultas", 0), "costo_usd": costo_usd(uso) if uso else 0},
        ensure_ascii=False, indent=1), encoding="utf-8")

    resumen = os.environ.get("GITHUB_STEP_SUMMARY")
    if resumen:
        caidas = [f"- {f['vp']}: {f['medio']} ({f.get('error', '')})" for f in registro if not f["ok"]]
        with open(resumen, "a", encoding="utf-8") as salida:
            salida.write(f"## Informe del {fecha_larga(hoy)}\n\n{len(incluidas)} noticias, {paginas} páginas. "
                         f"Fuentes: {ok} de {len(registro)}.\n\n" + ("\n".join(caidas) + "\n" if caidas else ""))

    usuario, clave = entorno.get("GMAIL_USUARIO"), entorno.get("GMAIL_CLAVE_APP")
    if not (usuario and clave):
        print("Falta configurar GMAIL_USUARIO y GMAIL_CLAVE_APP: el informe quedó guardado, pero no se envió.")
        return 3
    asunto = f"Informe de IA para negocios · {fecha_larga(hoy)}"
    try:
        argumentos = {"smtp": smtp} if smtp else {}
        correo.enviar(asunto, documento.correo_html(informe, pie), documento.texto_plano(informe, pie),
                      [ruta_pdf], usuario, clave, entorno.get("CORREO_DESTINO") or None, **argumentos)
    except Exception as error:
        print(f"El correo no salió: {type(error).__name__}: {error}")
        return 4
    print(f"Informe enviado: {len(incluidas)} noticias en {paginas} página{'s' if paginas != 1 else ''}.")
    return 0


if __name__ == "__main__":
    sys.exit(principal())
