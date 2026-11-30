"""Cómo llegan tus decisiones a la mesa.

1. En el issue diario: cada propuesta trae dos casillas, «Aprobar» y «Descartar». Se marcan desde el celular.
2. En un comentario del mismo issue, para dejar una nota o decidir por escrito: «P-0012: aprobar, después de Navidad».
3. Sin GitHub: una fila en estado/decisiones.csv con id, decisión y nota.

Solo cuentan los comentarios del dueño del repositorio, y solo cuentan las casillas escritas por la mesa (una línea
exacta «- [x] Aprobar» bajo el encabezado de la propuesta): el texto de las propuestas va citado con «>», así que
nada de lo que escriba el modelo puede parecer una casilla marcada.
"""
import csv
import io
import re

CASILLA = re.compile(r"^- \[([ xX])\] (Aprobar|Descartar)\s*$")
ENCABEZADO = re.compile(r"^### (P-\d{4})\b")
COMENTARIO = re.compile(
    r"\b(P-\d{4})\b\s*[:,\-–]?\s*(?:(aprobar|aprobada|apruebo|aprobado|descartar|descartada|descarto|descartado)\b)?"
    r"\s*[:,.\-–]?\s*(.*)", re.I)
DECISION = {"aprob": "aprobada", "descart": "descartada"}


def _decision(palabra):
    palabra = (palabra or "").lower()
    return next((v for k, v in DECISION.items() if palabra.startswith(k)), None)


def de_casillas(cuerpo):
    """{id: 'aprobada' | 'descartada'} según las casillas marcadas. Si están las dos marcadas, no cuenta."""
    marcas, actual = {}, None
    for linea in (cuerpo or "").replace("\r\n", "\n").split("\n"):
        encabezado = ENCABEZADO.match(linea)
        if encabezado:
            actual = encabezado.group(1)
            marcas.setdefault(actual, set())
            continue
        if linea.startswith("#"):
            actual = None
            continue
        casilla = CASILLA.match(linea)
        if casilla and actual and casilla.group(1).lower() == "x":
            marcas[actual].add(casilla.group(2))
    return {pid: ("aprobada" if m == {"Aprobar"} else "descartada") for pid, m in marcas.items()
            if m in ({"Aprobar"}, {"Descartar"})}


def de_comentarios(comentarios, dueno):
    """{id: (decisión o None, nota)} de los comentarios del dueño, en orden: el último manda."""
    resultado = {}
    for c in comentarios:
        if (c.get("user") or {}).get("login", "").lower() != (dueno or "").lower():
            continue
        for linea in (c.get("body") or "").splitlines():
            m = COMENTARIO.search(linea)
            if not m:
                continue
            pid, palabra, nota = m.group(1), m.group(2), m.group(3).strip()
            anterior = resultado.get(pid, (None, ""))
            resultado[pid] = (_decision(palabra) or anterior[0], nota[:300] or anterior[1])
    return resultado


def de_csv(texto):
    """{id: (decisión, nota)} del archivo estado/decisiones.csv."""
    resultado = {}
    for fila in csv.DictReader(io.StringIO(texto or "")):
        pid = (fila.get("id") or "").strip().upper()
        decision = _decision((fila.get("decision") or "").strip())
        if re.fullmatch(r"P-\d{4}", pid) and decision:
            resultado[pid] = (decision, (fila.get("nota") or "").strip()[:300])
    return resultado
