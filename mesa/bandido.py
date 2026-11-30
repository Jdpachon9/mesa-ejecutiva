"""El aprendizaje de la mesa: muestreo de Thompson, un algoritmo de aprendizaje por refuerzo para elegir temas.

Cada tema de cada vicepresidencia lleva dos cuentas: a (aprobadas + 1) y b (descartadas + 1). Con ellas, la
probabilidad de que apruebes la próxima propuesta de ese tema se describe con una curva Beta(a, b), cuyo centro es
a / (a + b). Cada mañana se saca un número al azar de la curva de cada tema y gana el más alto:

- Un tema con 3 aprobadas y 1 descartada tiene Beta(4, 2): centro en 67 % y curva angosta. Gana casi siempre.
- Un tema sin decisiones tiene Beta(1, 1): centro en 50 %, pero puede salir cualquier número. A veces gana, y así
  la mesa sigue explorando temas que todavía no conoce.

Una propuesta que Gobernanza bloquea le suma medio punto a b. El azar usa como semilla la sesión y la
vicepresidencia, así que la misma sesión elige lo mismo si se repite.
"""
import random

PREMIOS = {"aprobada": (1.0, 0.0), "descartada": (0.0, 1.0), "bloqueada": (0.0, 0.5)}


class Bandido:
    def __init__(self, estado=None):
        self.estado = estado or {}

    def _fila(self, vp, tema):
        return self.estado.get(vp, {}).get(tema) or {"a": 1.0, "b": 1.0, "aprobada": 0, "descartada": 0,
                                                    "bloqueada": 0}

    def cuentas(self, vp, tema):
        fila = self._fila(vp, tema)
        return float(fila["a"]), float(fila["b"])

    def elegir(self, vp, temas, semilla, evitar=None):
        """(tema elegido, muestra de cada tema). 'evitar' es el tema de la sesión anterior, para no repetir."""
        azar = random.Random(f"{semilla}-{vp}")
        candidatos = [t for t in temas if t != evitar] or list(temas)
        muestras = {t: azar.betavariate(*self.cuentas(vp, t)) for t in candidatos}
        return max(candidatos, key=lambda t: muestras[t]), {t: round(m, 3) for t, m in muestras.items()}

    def premiar(self, vp, tema, decision):
        if decision not in PREMIOS:
            return
        fila = dict(self._fila(vp, tema))
        da, db = PREMIOS[decision]
        fila["a"] += da
        fila["b"] += db
        fila[decision] += 1
        self.estado.setdefault(vp, {})[tema] = fila

    def resumen(self, vp, temas, semilla="resumen", muestras=4000):
        """Por tema: cuentas, centro de la curva y la franja donde cae el 80 % del azar (para dibujarla)."""
        azar = random.Random(f"{semilla}-{vp}")
        filas = []
        for t in temas:
            fila = self._fila(vp, t)
            a, b = float(fila["a"]), float(fila["b"])
            sorteo = sorted(azar.betavariate(a, b) for _ in range(muestras))
            filas.append({"tema": t, "a": a, "b": b, "aprobadas": fila["aprobada"], "descartadas": fila["descartada"],
                          "bloqueadas": fila["bloqueada"], "centro": round(a / (a + b), 3),
                          "bajo": round(sorteo[int(0.1 * muestras)], 3), "alto": round(sorteo[int(0.9 * muestras)], 3)})
        return filas
