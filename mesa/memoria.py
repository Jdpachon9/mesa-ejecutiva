"""La memoria de la mesa: cada propuesta que se hizo, en qué quedó y la nota del dueño. Vive en estado/.

- propuestas.jsonl: una propuesta por línea (id, fecha, producto, vicepresidencia, tema, título, resumen, estado,
  nota). Las de antes del 5 de diciembre de 2026 no traen producto: eran de PriceX.
- bandido.json: las cuentas del aprendizaje (ver bandido.py).
- mesa.json: cuántas sesiones van y el último tema de cada vicepresidencia.
"""
import json
from datetime import date, timedelta

from .texto import parecido

ESTADOS_ABIERTOS = {"pendiente"}
PRODUCTO_ANTERIOR = "Jdpachon9/pricex-2"  # el de las propuestas que no dicen de cuál producto son


def de_producto(p, producto):
    return producto is None or (p.get("producto") or PRODUCTO_ANTERIOR).lower() == producto.lower()


class Memoria:
    def __init__(self, carpeta):
        self.carpeta = carpeta
        self.propuestas = []
        archivo = carpeta / "propuestas.jsonl"
        if archivo.exists():
            for linea in archivo.read_text(encoding="utf-8").splitlines():
                if linea.strip():
                    self.propuestas.append(json.loads(linea))
        self.bandido = self._leer("bandido.json", {})
        self.mesa = self._leer("mesa.json", {"sesiones": 0, "ultimo_tema": {}, "ultima_sesion": None})

    def _leer(self, nombre, vacio):
        archivo = self.carpeta / nombre
        return json.loads(archivo.read_text(encoding="utf-8")) if archivo.exists() else vacio

    def guardar(self):
        self.carpeta.mkdir(parents=True, exist_ok=True)
        (self.carpeta / "propuestas.jsonl").write_text(
            "".join(json.dumps(p, ensure_ascii=False) + "\n" for p in self.propuestas), encoding="utf-8")
        for nombre, datos in (("bandido.json", self.bandido), ("mesa.json", self.mesa)):
            (self.carpeta / nombre).write_text(json.dumps(datos, ensure_ascii=False, indent=1) + "\n",
                                               encoding="utf-8")

    def siguiente_id(self, ya_usados=0):
        return f"P-{len(self.propuestas) + ya_usados + 1:04d}"

    def buscar(self, pid):
        return next((p for p in self.propuestas if p["id"] == pid), None)

    def de_vp(self, vp, n=5, producto=None):
        return [p for p in self.propuestas if p["vp"] == vp and de_producto(p, producto)][-n:]

    def recientes(self, hoy, dias, producto=None):
        limite = (hoy - timedelta(days=dias)).isoformat()
        return [p for p in self.propuestas if p["fecha"] >= limite and de_producto(p, producto)]

    def mas_parecida(self, texto, hoy, dias, otras=(), producto=None):
        """(propuesta, similitud) de la idea más parecida entre las de los últimos 'dias' y las de hoy, del mismo
        producto."""
        mejor, valor = None, 0.0
        for p in list(self.recientes(hoy, dias, producto)) + list(otras):
            s = parecido(texto, p["texto_comparable"])
            if s > valor:
                mejor, valor = p, s
        return mejor, round(valor, 2)

    def decidir(self, pid, decision, nota, cuando, por):
        """Registra una decisión. Devuelve la propuesta si cambió de estado (para premiar al tema), o None."""
        p = self.buscar(pid)
        if not p:
            return None
        cambio = p["estado"] in ESTADOS_ABIERTOS and decision in ("aprobada", "descartada", "sin_decision")
        if nota and nota != p.get("nota"):
            p["nota"] = nota
        if cambio:
            p["estado"] = decision
            p["decidida"] = cuando.isoformat() if isinstance(cuando, date) else cuando
            p["decidida_por"] = por
            return p
        return None
