"""El uso real de la página en vivo de PriceX, leído de su hoja de Google Sheets.

Cada fila es un mensaje, con datos estructurados (producto, acción, motivos, tiempos, costo); la hoja nunca guarda el
texto que escribe la persona. La mesa solo usa las filas de visitantes reales (no las de las pruebas) y solo le pasa a
las vicepresidencias totales y porcentajes. Se conecta con dos secretos: HOJA_DE_USO_URL y HOJA_DE_USO_CUENTA (el
JSON de la cuenta de servicio, pegado como texto en el secreto; el archivo nunca se sube al repositorio).
"""
import json
import os
from datetime import datetime, timezone


def leer_hoja(url, cuenta):
    """(encabezado, filas como diccionarios) de la primera pestaña. Solo hace falta gspread si la hoja está conectada."""
    import gspread
    cliente = gspread.service_account_from_dict(json.loads(cuenta))
    hoja = cliente.open_by_url(url).sheet1
    try:
        valores = hoja.get_all_values(value_render_option="UNFORMATTED_VALUE")
    except TypeError:
        valores = hoja.get_all_values()
    if not valores:
        return [], []
    encabezado = [str(c) for c in valores[0]]
    return encabezado, [dict(zip(encabezado, fila)) for fila in valores[1:] if any(str(v).strip() for v in fila)]


def momento(valor):
    try:
        m = datetime.fromisoformat(str(valor).replace("Z", "+00:00"))
    except ValueError:
        return None
    return m if m.tzinfo else m.replace(tzinfo=timezone.utc)


def visitantes(filas):
    """Solo los mensajes de visitantes reales, con su momento ya leído."""
    salida = []
    for f in filas:
        if str(f.get("origen", "")).strip() != "visitante":
            continue
        m = momento(f.get("momento"))
        if m:
            salida.append({**f, "_momento": m})
    return salida


def tomar():
    """(encabezado, filas de visitantes, procedencia, nota). Sin los dos secretos, o si la hoja falla, la mesa sesiona
    igual y lo dice en el acta; nunca rellena con cifras inventadas."""
    url, cuenta = os.environ.get("HOJA_DE_USO_URL"), os.environ.get("HOJA_DE_USO_CUENTA")
    if not url or not cuenta:
        return None, None, None, "La mesa todavía no lee la hoja de uso de la página en vivo: faltan sus dos secretos."
    try:
        encabezado, filas = leer_hoja(url, cuenta)
    except Exception as error:  # nunca se muestra el contenido de los secretos, solo el tipo de error
        return None, None, None, f"No se pudo leer la hoja de uso ({type(error).__name__})."
    reales = visitantes(filas)
    return encabezado, reales, {"filas": len(filas), "visitantes": len(reales)}, None
