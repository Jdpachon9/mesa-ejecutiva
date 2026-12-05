"""Qué debe traer una propuesta y cómo la revisa el código antes de que llegue al acta.

El modelo propone; el código verifica. La regla es que lo que un agente afirma tiene que tener respaldo literal en
un texto que no escribió él. Aquí eso significa tres cosas:
- Cada cita de un artículo tiene que estar, palabra por palabra, en el texto que la mesa leyó de ese artículo.
- Cada cita del uso del producto tiene que estar, palabra por palabra, en lo que escribió la vicepresidencia o en la
  respuesta de esa conversación.
- Cada cifra del producto tiene que estar copiada tal cual del expediente del repositorio o de las mediciones del día.
Una propuesta sin ningún respaldo verificable no entra a las decisiones del día. Y como el foco de la mesa es el
dinero, toda propuesta trae su efecto en plata: quién paga y cuánto, o qué costo baja.
"""
from .texto import cifras, comparable, de, normalizar, una_linea


def forma(corto="el producto", chat="el producto"):
    return f"""{{
  "titulo": "la mejora en máximo 12 palabras",
  "tendencia": "qué está pasando afuera, en 1 o 2 frases, con el id del artículo entre corchetes, por ejemplo [F2]",
  "evidencia": [
    {{"fuente": "F2", "cita": "una frase copiada tal cual del artículo, de 6 a 30 palabras, en su idioma original"}},
    {{"fuente": "U-003", "cita": "una frase copiada tal cual de lo que escribiste o de la respuesta {de(chat)}"}}
  ],
  "problema": "qué problema u oportunidad {de(corto)} ataca, en 1 o 2 frases, apoyado en lo que viste y en tus mediciones",
  "propuesta": "qué hacer, en 2 o 3 frases concretas",
  "dinero": "el efecto en plata, en 1 o 2 frases: quién paga y cuánto, o qué costo baja y cuánto; si la cifra es un supuesto tuyo, dilo",
  "metrica": "una de tus métricas, escrita tal cual",
  "impacto": 3,
  "esfuerzo": "S, M o L (S: días; M: un par de semanas; L: más de un mes)",
  "experimento": {{"prueba": "cómo probarlo en pequeño, con clientes reales", "criterio_exito": "la meta con una cifra", "dias": 14}},
  "riesgos": ["máximo 3 riesgos, cortos"],
  "dato_interno": "una cifra {de(corto)} copiada tal cual del expediente o de tus mediciones, o vacío"
}}"""


FORMA = forma()
TEXTOS = {"titulo": 120, "tendencia": 400, "problema": 400, "propuesta": 700, "dinero": 400}
ESFUERZOS = {"s": "S", "m": "M", "l": "L", "bajo": "S", "medio": "M", "alto": "L", "pequeno": "S", "grande": "L"}
PALABRAS_CITA = (5, 35)


class Incompleta(ValueError):
    pass


def _entero(valor, minimo, maximo, defecto):
    try:
        return max(minimo, min(maximo, int(round(float(valor)))))
    except (TypeError, ValueError):
        return defecto


def verificar_cita(cita, texto):
    """True si la cita, sin contar puntuación ni mayúsculas, está palabra por palabra en el texto leído."""
    c = comparable(cita)
    return bool(texto) and PALABRAS_CITA[0] <= len(c.split()) <= PALABRAS_CITA[1] and c in comparable(texto)


def validar(crudo, vp, fuentes, contexto):
    """(propuesta limpia, avisos). Lanza Incompleta si falta lo mínimo, para pedirle al modelo que la rehaga."""
    if not isinstance(crudo, dict):
        raise Incompleta("la respuesta debe ser un objeto JSON con la forma pedida")
    faltan = [c for c in TEXTOS if not str(crudo.get(c) or "").strip()]
    if faltan:
        raise Incompleta("faltan estos campos: " + ", ".join(faltan))
    avisos = []
    p = {c: una_linea(crudo.get(c), maximo) for c, maximo in TEXTOS.items()}

    metrica = una_linea(crudo.get("metrica"), 120)
    conocidas = {normalizar(m): m for m in vp["metricas"]}
    p["metrica"] = conocidas.get(normalizar(metrica), metrica)
    p["metrica_conocida"] = normalizar(metrica) in conocidas  # si no, el puntaje limita el impacto y lo explica

    p["impacto"] = _entero(crudo.get("impacto"), 1, 5, 3)
    esfuerzo = normalizar(crudo.get("esfuerzo"))[:7].strip()
    p["esfuerzo"] = ESFUERZOS.get(esfuerzo) or ESFUERZOS.get(esfuerzo[:1], "M")

    exp = crudo.get("experimento") if isinstance(crudo.get("experimento"), dict) else {}
    p["experimento"] = {"prueba": una_linea(exp.get("prueba"), 300),
                        "criterio_exito": una_linea(exp.get("criterio_exito"), 200),
                        "dias": _entero(exp.get("dias"), 1, 90, 14)}

    riesgos = crudo.get("riesgos") if isinstance(crudo.get("riesgos"), list) else []
    p["riesgos"] = [una_linea(r, 200) for r in riesgos if str(r or "").strip()][:3]

    por_id = {f["id"]: f for f in fuentes}
    evidencia, inventadas, fallidas = [], [], 0
    for item in (crudo.get("evidencia") if isinstance(crudo.get("evidencia"), list) else [])[:3]:
        if not isinstance(item, dict):
            continue
        fid = str(item.get("fuente") or "").strip().strip("[]").upper()
        cita = una_linea(item.get("cita"), 400).strip(" \"'«»“”‘’")
        if fid not in por_id:
            inventadas.append(fid or "sin id")
            continue
        verificada = verificar_cita(cita, por_id[fid].get("texto"))
        fallidas += not verificada
        evidencia.append({"fuente": fid, "cita": cita, "verificada": verificada,
                          "tipo": por_id[fid].get("tipo") or "articulo"})
    if inventadas:
        avisos.append("Citó artículos que no se le entregaron; se quitaron: " + ", ".join(inventadas) + ".")
    if fallidas:
        avisos.append(f"{fallidas} {'cita no aparece' if fallidas == 1 else 'citas no aparecen'} tal cual en su "
                      "fuente; no cuentan como respaldo.")
    p["evidencia"] = evidencia
    usados = dict.fromkeys([e["fuente"] for e in evidencia] +
                           [i for i in por_id if f"[{i}]" in str(crudo.get("tendencia") or "")])
    p["fuentes"] = [{k: v for k, v in por_id[i].items() if k not in ("texto", "turnos")} for i in usados
                    if por_id[i].get("tipo") != "uso"]

    dato = una_linea(crudo.get("dato_interno"), 300).strip(" \"'«»“”‘’.")
    p["dato_interno"] = dato
    # La cifra cuenta si trae un número y está copiada tal cual (sin contar puntuación ni mayúsculas) de lo que se le dio
    p["dato_verificado"] = bool(cifras(dato)) and comparable(dato) in comparable(contexto)
    p["respaldo"] = any(e["verificada"] for e in evidencia) or p["dato_verificado"]
    return p, avisos


REVISION = """[
  {"id": "P-0000", "veredicto": "sin reparos | con condiciones | bloquear",
   "riesgo": "el riesgo principal en una frase, o vacío", "condicion": "qué debe cumplirse para seguir, o vacío"}
]"""
VEREDICTOS = {"sin reparos": "sin reparos", "con condiciones": "con condiciones", "bloquear": "bloquear",
              "bloqueada": "bloquear", "sin_reparos": "sin reparos", "con_condiciones": "con condiciones"}


def validar_revision(crudo, ids):
    """{id: revisión} solo para las propuestas que se le dieron a revisar. Lo que falte queda sin revisión."""
    if isinstance(crudo, dict):
        crudo = crudo.get("revisiones") or crudo.get("revision") or [crudo]
    revisiones = {}
    for r in crudo if isinstance(crudo, list) else []:
        if not isinstance(r, dict):
            continue
        pid = str(r.get("id") or "").strip().upper()
        veredicto = VEREDICTOS.get(normalizar(r.get("veredicto")))
        if pid in ids and veredicto and pid not in revisiones:
            revisiones[pid] = {"veredicto": veredicto, "riesgo": una_linea(r.get("riesgo"), 250),
                               "condicion": una_linea(r.get("condicion"), 250)}
            if veredicto == "bloquear" and not revisiones[pid]["riesgo"]:
                revisiones[pid]["veredicto"] = "con condiciones"  # bloquear exige decir por qué
    return revisiones
