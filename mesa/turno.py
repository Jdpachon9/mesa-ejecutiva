"""Decide qué edición toca y si hace falta prepararla. El flujo de GitHub lo consulta antes de instalar nada:
python -m mesa.turno

La edición cierra la noche anterior, como en un periódico: desde la hora de cierre ya se prepara la del día siguiente.
Si alguna sección quedó pendiente porque el modelo no respondió, los siguientes intentos la completan antes de que
empiece el día. Después ya no cambia.
"""
import json
import os
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from . import config


def fecha_de_edicion(ahora):
    return (ahora + timedelta(days=1)).date() if ahora.hour >= config.HORA_DE_CIERRE else ahora.date()


def pendientes(fecha):
    """Las secciones que faltan en la última edición preparada, si es la de esa fecha."""
    try:
        ultima = json.loads((config.ARCHIVO_ESTADO.parent / "ultima_ejecucion.json").read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return []
    return ultima.get("pendientes", []) if ultima.get("fecha") == fecha.isoformat() else []


def decidir(evento, ahora):
    """{"fecha", "trabajar", "rehacer"}. Lo que se lanza a mano o al cambiar el código siempre trabaja con el día de hoy."""
    if evento != "schedule":
        return {"fecha": ahora.date().isoformat(), "trabajar": "si", "rehacer": ""}
    fecha = fecha_de_edicion(ahora)
    existe = (config.CARPETA_INFORMES / f"{fecha.isoformat()}.pdf").exists()
    a_tiempo = fecha > ahora.date() or ahora.hour < config.HORA_DE_APERTURA
    completar = existe and a_tiempo and bool(pendientes(fecha))
    return {"fecha": fecha.isoformat(), "trabajar": "si" if completar or not existe else "no",
            "rehacer": "true" if completar else ""}


if __name__ == "__main__":
    for clave, valor in decidir(os.environ.get("GITHUB_EVENT_NAME", ""), datetime.now(ZoneInfo(config.ZONA))).items():
        print(f"{clave}={valor}")
