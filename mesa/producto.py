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
    corto: str = ""      # cómo se nombra en una frase: «el proyecto»
    chat: str = ""       # lo que usan las vicepresidencias antes de proponer: «el chat del proyecto»
    aviso: str = ""      # la aclaración que va al pie de las páginas
    enlace_texto: str = ""
    foco: str = ""       # el foco de la mesa, si el dueño lo fijó

    def __post_init__(self):
        self.corto = self.corto or self.nombre
        self.chat = self.chat or self.nombre

    def como_acta(self):
        """Lo que guarda cada acta del producto, para que sus páginas se vean bien aunque después cambie."""
        return {"nombre": self.nombre, "corto": self.corto, "chat": self.chat, "enlace": self.enlace,
                "enlace_texto": self.enlace_texto, "logo": self.logo, "repositorio": self.repositorio,
                "aviso": self.aviso}


def _seccion(cuerpo, titulo):
    m = re.search(rf"^## {titulo}.*?\n(.*?)(?=^## |\Z)", cuerpo, re.S | re.M)
    return m.group(1).strip() if m else ""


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
    reglas = [l[2:].strip() for l in _seccion(cuerpo, "Reglas").splitlines() if l.startswith("- ")]
    return Producto(nombre=datos.get("nombre", "el producto"), descripcion=datos.get("descripcion", ""),
                    enlace=datos.get("enlace", ""), repositorio=datos.get("repositorio", ""),
                    logo=datos.get("logo", ""), texto=cuerpo.strip(), reglas=reglas, corto=datos.get("corto", ""),
                    chat=datos.get("chat", ""), aviso=datos.get("aviso", ""),
                    enlace_texto=datos.get("enlace_texto", ""), foco=_seccion(cuerpo, "Foco"))
