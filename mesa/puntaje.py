"""El puntaje ICE de cada propuesta: impacto por confianza por facilidad, de 1 a 125. Lo calcula el código, con
reglas fijas que se pueden auditar; el modelo solo estima el impacto.

- Impacto (1 a 5): lo estima la vicepresidencia. Si la métrica no es una de las que mide, se limita a 3.
- Confianza (1 a 5): empieza en 1 y suma un punto por cada respaldo verificado: una cita que está de verdad en un
  artículo leído, una cita que está de verdad en una conversación con el producto, una cifra del producto copiada tal
  cual del expediente o de las mediciones, un experimento con meta numérica y la revisión de Gobernanza sin reparos
  (con cinco respaldos se queda en 5).
- Facilidad (1, 3 o 5): esfuerzo L, M o S.
"""
import re

from .texto import de

FACILIDAD = {"S": 5, "M": 3, "L": 1}


def calcular(p, revisada_por_otra=True, corto="el producto", chat="el producto"):
    impacto = p["impacto"] if p["metrica_conocida"] else min(p["impacto"], 3)
    respaldos = []
    citas = sum(e["verificada"] for e in p["evidencia"] if e.get("tipo") != "uso")
    if citas:
        respaldos.append("una cita verificada en un artículo" if citas == 1 else f"{citas} citas verificadas en artículos")
    usos = sum(e["verificada"] for e in p["evidencia"] if e.get("tipo") == "uso")
    if usos:
        respaldos.append(f"una prueba verificada en su uso {de(chat)}" if usos == 1 else
                         f"{usos} pruebas verificadas en su uso {de(chat)}")
    if p["dato_verificado"]:
        respaldos.append(f"una cifra {de(corto)} verificada")
    if re.search(r"\d", p["experimento"]["criterio_exito"] or ""):
        respaldos.append("un experimento con meta numérica")
    revision = p.get("revision") or {}
    if revisada_por_otra and revision.get("veredicto") == "sin reparos":
        respaldos.append("Gobernanza sin reparos")
    confianza = min(5, 1 + len(respaldos))
    facilidad = FACILIDAD[p["esfuerzo"]]
    explicacion = [f"Impacto {impacto}" + ("" if impacto == p["impacto"] else
                                           f" (estimó {p['impacto']}, pero la métrica no es de las suyas)"),
                   f"confianza {confianza}" + (f" por {', '.join(respaldos)}" if respaldos else " (sin respaldos)"),
                   f"facilidad {facilidad} (esfuerzo {p['esfuerzo']})"]
    return {"impacto": impacto, "confianza": confianza, "facilidad": facilidad,
            "total": impacto * confianza * facilidad, "explicacion": "; ".join(explicacion) + "."}
