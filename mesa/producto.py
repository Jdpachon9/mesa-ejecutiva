"""La ficha del producto asesorado: unos datos arriba (entre líneas ---) y el texto que leen las vicepresidencias."""
import re
from dataclasses import dataclass, field

from .config import RAIZ


@dataclass
class Producto:
    nombre: str
    descripcion: str
    enlace: str
    repositorio: str
    logo: str            # ruta dentro del repositorio, se copia al sitio
    texto: str           # la ficha completa, tal cual la leen las vicepresidencias
    reglas: list = field(default_factory=list)


def leer(ruta):
    ruta = RAIZ / ruta if not str(ruta).startswith("/") else ruta
    with open(ruta, encoding="utf-8") as archivo:
        crudo = archivo.read()
    datos, cuerpo = {}, crudo
    partes = re.match(r"^---\s*\n(.*?)\n---\s*\n(.*)$", crudo, re.S)
    if partes:
        for linea in partes.group(1).splitlines():
            if ":" in linea:
                clave, valor = linea.split(":", 1)
                datos[clave.strip()] = valor.strip()
        cuerpo = partes.group(2)
    reglas = []
    seccion = re.search(r"^## Reglas.*?\n(.*?)(?=^## |\Z)", cuerpo, re.S | re.M)
    if seccion:
        reglas = [l[2:].strip() for l in seccion.group(1).splitlines() if l.startswith("- ")]
    return Producto(nombre=datos.get("nombre", "el producto"), descripcion=datos.get("descripcion", ""),
                    enlace=datos.get("enlace", ""), repositorio=datos.get("repositorio", ""),
                    logo=datos.get("logo", ""), texto=cuerpo.strip(), reglas=reglas)
