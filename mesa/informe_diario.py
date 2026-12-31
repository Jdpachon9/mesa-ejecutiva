"""El informe diario de la mesa ejecutiva.

1. Cada vicepresidencia revisa sus fuentes y escoge hasta dos noticias de IA que no hayan salido antes.
2. Lee el artículo completo de las escogidas y las redacta; el código comprueba identificadores y cifras.
3. El editor escribe el resumen ejecutivo y desarrolla la noticia que abre la edición.
4. Los montos pasan a pesos colombianos con las tasas oficiales del día.
   Si el modelo está saturado, las secciones que faltan se intentan de nuevo. Nada se publica sin redactar en español.
5. Se arma la edición (máximo tres páginas), se guarda en informes/ y se actualiza la página.

Uso: python -m mesa.informe_diario
Variables: GEMINI_API_KEY y, opcionales, MESA_MODELO, MESA_FECHA (el día de la edición) y MESA_REHACER=true.
"""
import json
import os
import sys
import time
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from . import config, documento, edicion, moneda, noticias, redaccion, sitio
from .fuentes import VICEPRESIDENCIAS
from .llm import ErrorDelModelo, Gemini, costo_usd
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


def trabajo_del_area(modelo, vp, candidatas, robots, bajar, tasas=None):
    """(noticias, observación) de una vicepresidencia. Las noticias son None si no se pudieron redactar: el modelo no
    respondió o nada pasó la revisión."""
    if not candidatas:
        return [], ""
    try:
        elegidas = noticias.leer_escogidas(redaccion.seleccionar(modelo, vp, candidatas), vp["noticias"], robots, bajar)
        redactadas, problemas = redaccion.redactar(modelo, vp, elegidas, tasas)
    except ErrorDelModelo as error:
        return None, str(error)
    return (redactadas or None) if elegidas else [], problemas


def abrir_edicion(modelo, secciones, tasas=None):
    """El resumen ejecutivo del editor y, desarrollada, la noticia que abre la edición: la primera que escogió el editor
    entre las que se pudieron leer completas."""
    redactadas = [x for s in secciones for x in s["noticias"]]
    apertura = redaccion.editar(modelo, redactadas, tasas)
    if apertura["esencial"]:
        largo = {x["id"]: noticias.palabras(x) for x in redactadas}
        abre = next((f for f in apertura["esencial"] if largo[f["id"]] >= config.PALABRAS_PRINCIPAL), apertura["esencial"][0])
        apertura["esencial"] = [abre] + [f for f in apertura["esencial"] if f is not abre]
        if largo[abre["id"]] >= config.PALABRAS_COMPLETA:
            for s in secciones:
                s["noticias"] = [redaccion.desarrollar(modelo, x, tasas) if x["id"] == abre["id"] else x for x in s["noticias"]]
    return apertura


def principal(entorno=None, bajar=noticias.descargar, modelo=None, ahora=None, esperar=time.sleep):
    entorno = os.environ if entorno is None else entorno
    ahora = ahora or datetime.now(ZoneInfo(config.ZONA))
    hoy = date.fromisoformat(entorno["MESA_FECHA"]) if entorno.get("MESA_FECHA") else ahora.date()
    config.CARPETA_INFORMES.mkdir(parents=True, exist_ok=True)
    ruta = config.CARPETA_INFORMES / f"{hoy.isoformat()}.pdf"

    rehacer = (entorno.get("MESA_REHACER") or "").lower() == "true"
    if ruta.exists() and not rehacer:
        print(f"La edición del {hoy} ya existe.")
        sitio.construir()
        return 0

    publicadas = cargar_estado()
    if rehacer:     # las noticias de la edición que se reemplaza vuelven a estar disponibles
        publicadas = [p for p in publicadas if p.get("fecha") != hoy.isoformat()]
    previas = {"enlaces": {p["enlace"] for p in publicadas}, "titulos": [p["titulo"] for p in publicadas]}
    if modelo is None and entorno.get("GEMINI_API_KEY"):
        modelo = Gemini(entorno["GEMINI_API_KEY"])
    robots = noticias.Robots(bajar)

    if modelo is None:
        print("::warning::Falta GEMINI_API_KEY: no se preparó la edición.")
        sitio.construir()
        return 0

    tasas = moneda.tasas_del_dia(bajar, hoy)
    trabajo, vistas, registro = {}, [], []
    for vp in VICEPRESIDENCIAS:
        candidatas, fuentes = noticias.candidatas(vp, ahora, previas, bajar, vistas)
        registro += [{**f, "vp": vp["nombre"]} for f in fuentes]
        elegidas, observacion = trabajo_del_area(modelo, vp, candidatas, robots, bajar, tasas)
        trabajo[vp["clave"]] = {"candidatas": candidatas, "noticias": elegidas, "observacion": observacion}
        vistas += elegidas or []
    for pausa in config.VUELTAS_EXTRA:      # la saturación suele durar minutos: se vuelve a las secciones que faltan
        faltan = [vp for vp in VICEPRESIDENCIAS if trabajo[vp["clave"]]["noticias"] is None]
        if not faltan:
            break
        esperar(pausa)
        for vp in faltan:
            t = trabajo[vp["clave"]]
            libres = [c for c in t["candidatas"] if not noticias.es_repetida(c, vistas)]
            t["noticias"], t["observacion"] = trabajo_del_area(modelo, vp, libres, robots, bajar, tasas)
            vistas += t["noticias"] or []

    secciones, pendientes = [], []
    for vp in VICEPRESIDENCIAS:
        t = trabajo[vp["clave"]]
        elegidas = [{**x, "vp": vp["nombre"]} for x in t["noticias"] or []]
        if t["noticias"] is None:
            pendientes.append(vp["nombre"])
        nota = "" if elegidas else ("Esta sección no tiene notas en la edición de hoy." if t["noticias"] is None else
                                    "Sus fuentes no trajeron hoy novedades relevantes para esta área." if t["candidatas"] else
                                    "Sus fuentes no publicaron novedades sobre IA en los últimos días.")
        secciones.append({"clave": vp["clave"], "nombre": vp["nombre"], "noticias": elegidas, "nota": nota})
        print(f"{vp['nombre']}: {len(t['candidatas'])} candidatas, {len(elegidas)} en el informe"
              + (f" ({t['observacion']})" if t["observacion"] else ""))
    if len(VICEPRESIDENCIAS) - len(pendientes) < config.SECCIONES_MINIMAS or not any(s["noticias"] for s in secciones):
        print(f"::warning::La edición del {hoy} no se publicó: el modelo no redactó {', '.join(pendientes) or 'ninguna sección'}. "
              "Queda para el próximo intento.")
        sitio.construir()
        return 0

    apertura = abrir_edicion(modelo, secciones, tasas)
    if not apertura["esencial"]:
        pendientes.append("Resumen ejecutivo")
    secciones, apertura = moneda.edicion_en_pesos(secciones, apertura, tasas)
    informe, paginas = edicion.pdf_del_dia(hoy, secciones, apertura, ruta)
    incluidas = [x for s in informe["secciones"] for x in s["noticias"]]
    ruta.with_suffix(".md").write_text(documento.markdown(informe), encoding="utf-8")
    edicion.guardar(edicion.de_informe(informe), ruta.with_suffix(".json"))
    guardar_estado(publicadas, incluidas, hoy)
    try:
        sitio.construir()
    except Exception as error:      # la edición queda guardada aunque la página no se haya podido actualizar
        print(f"::warning::La página no se actualizó: {type(error).__name__}: {error}")

    ok = sum(1 for f in registro if f["ok"])
    uso = modelo.uso if isinstance(getattr(modelo, "uso", None), dict) else {}
    (config.ARCHIVO_ESTADO.parent / "ultima_ejecucion.json").write_text(json.dumps({
        "fecha": hoy.isoformat(), "paginas": paginas, "noticias": len(incluidas), "fuentes": registro,
        "pendientes": pendientes, "consultas_al_modelo": uso.get("consultas", 0), "costo_usd": costo_usd(uso) if uso else 0},
        ensure_ascii=False, indent=1), encoding="utf-8")
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        caidas = [f"- {f['vp']}: {f['medio']} ({f.get('error', '')})" for f in registro if not f["ok"]]
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as salida:
            salida.write(f"## Edición del {fecha_larga(hoy)}\n\n{len(incluidas)} noticias, {paginas} páginas. "
                         f"Fuentes: {ok} de {len(registro)}.\n\n" + ("\n".join(caidas) + "\n" if caidas else ""))
    print(f"Edición lista: {len(incluidas)} noticias en {paginas} página{'s' if paginas != 1 else ''}; "
          f"respondieron {ok} de {len(registro)} fuentes.")
    return 0


if __name__ == "__main__":
    sys.exit(principal())
