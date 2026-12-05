"""El uso real del proyecto: la hoja de Google Sheets donde el chat de WhatsApp guarda el piloto.

La hoja tiene tres pestañas: inscritos (una fila por persona que se inscribe, con su autorización de datos), mensajes
(lo que le dejan al equipo) y solicitudes (pedidos de borrar datos). Trae datos personales, así que la mesa los lee
solo para contar: a las vicepresidencias y al acta (que es pública) llegan totales y porcentajes, nunca un nombre, un
teléfono, un municipio ni un texto escrito por alguien.

Se conecta con dos secretos: HOJA_PILOTO_URL y HOJA_PILOTO_CUENTA (el JSON de la cuenta de servicio, pegado como
texto en el secreto; el archivo nunca se sube al repositorio). La cuenta necesita solo permiso de lectura.
"""
import json
import os
from datetime import datetime
from zoneinfo import ZoneInfo

PESTAÑAS = ("inscritos", "mensajes", "solicitudes")
BOGOTA = ZoneInfo("America/Bogota")


def leer_hoja(url, cuenta):
    """{pestaña: (encabezado, filas como diccionarios)}. Solo hace falta gspread si la hoja está conectada."""
    import gspread
    libro = gspread.service_account_from_dict(json.loads(cuenta)).open_by_url(url)
    datos = {}
    for nombre in PESTAÑAS:
        try:
            hoja = libro.worksheet(nombre)
        except Exception:  # el chat crea cada pestaña la primera vez que la necesita
            datos[nombre] = ([], [])
            continue
        valores = hoja.get_all_values()
        if not valores:
            datos[nombre] = ([], [])
            continue
        encabezado = [str(c) for c in valores[0]]
        datos[nombre] = (encabezado, [dict(zip(encabezado, fila)) for fila in valores[1:]
                                      if any(str(v).strip() for v in fila)])
    return datos


def momento(valor):
    """La fecha que escribe el chat («2026-12-05 09:30», hora de Colombia) o una ISO con zona."""
    texto = str(valor or "").strip()
    if not texto:
        return None
    try:
        m = datetime.fromisoformat(texto.replace("Z", "+00:00"))
    except ValueError:
        try:
            m = datetime.strptime(texto[:16], "%Y-%m-%d %H:%M")
        except ValueError:
            return None
    return m if m.tzinfo else m.replace(tzinfo=BOGOTA)


def preparar(crudo):
    """{pestaña: filas con su momento ya leído} y {pestaña: encabezado}. Las filas sin fecha cuentan igual."""
    filas, encabezados = {}, {}
    for nombre in PESTAÑAS:
        encabezado, lista = crudo.get(nombre, ([], []))
        encabezados[nombre] = encabezado
        filas[nombre] = [{**f, "_momento": momento(f.get("fecha"))} for f in lista]
    return {"filas": filas, "encabezados": encabezados}


def tomar():
    """(datos, procedencia, nota). Sin los dos secretos, o si la hoja falla, la mesa sesiona igual y lo dice en el
    acta; nunca rellena con cifras inventadas."""
    url, cuenta = os.environ.get("HOJA_PILOTO_URL"), os.environ.get("HOJA_PILOTO_CUENTA")
    if not url or not cuenta:
        return None, None, ("La mesa todavía no lee la hoja de inscritos del piloto: faltan sus dos secretos (el chat "
                            "aún no está publicado en WhatsApp o no se conectó).")
    try:
        datos = preparar(leer_hoja(url, cuenta))
    except Exception as error:  # nunca se muestra el contenido de los secretos, solo el tipo de error
        return None, None, f"No se pudo leer la hoja de inscritos ({type(error).__name__})."
    procedencia = {p: len(datos["filas"][p]) for p in PESTAÑAS}
    return datos, procedencia, None
