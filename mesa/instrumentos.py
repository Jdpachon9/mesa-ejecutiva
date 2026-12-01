"""Lo que mide cada vicepresidencia antes de proponer.

Cada medición sale de datos reales: el uso de la página en vivo (solo visitantes, nunca las pruebas), el código del
repositorio de PriceX y su ficha pública en GitHub. Si falta una fuente, la medición lo dice; nunca se rellena con un
número inventado. Lo único que no es medido es la comisión de 4 %, que es el supuesto del caso de negocio de PriceX y
así se rotula.
"""
import math
import os
import re
import statistics
from collections import Counter, defaultdict
from datetime import timedelta
from zoneinfo import ZoneInfo

from . import config
from .texto import dolares, normalizar, numero, plural, porcentaje

BOGOTA = ZoneInfo(config.ZONA)
SIN_HOJA = "sin datos: la hoja de uso de la página en vivo no está conectada"

MOTIVOS = {
    "texto_sospechoso": "traían instrucciones escondidas",
    "otro_producto": "eran otro producto o un accesorio",
    "otra_marca": "eran de otra marca",
    "otro_modelo": "eran otro modelo",
    "otra_especificacion": "tenían otra capacidad, tamaño o edición",
    "otro_color": "eran de otro color",
    "sin_dato": "no confirmaban un dato pedido",
    "otro_estado": "no estaban en el estado pedido",
    "vendedor_no_confiable": "eran de vendedores poco confiables",
    "llega_tarde": "no llegaban a tiempo",
    "sobre_presupuesto": "pasaban del presupuesto",
}
SITUACIONES = {"sin_resultados": "no encontró nada que cumpla", "fuera_de_presupuesto": "nada cabía en el presupuesto"}
AGENTES = {"coordinador": "Coordinador", "interprete": "Intérprete", "revisor": "Revisor", "buscador": "Buscador",
           "lector_de_atributos": "Lector de atributos", "redactor": "Redactor"}
RESULTADOS_AGENTE = ("usado", "sin_cambios", "rechazado", "fallo")
# Las columnas que PriceX declara en pricex/tablero.py: todas son datos estructurados, ninguna es texto libre
COLUMNAS_ESTRUCTURADAS = set("""momento origen version corrida conjunto accion_ok top1 grave entendio sesion turno
movimiento accion situacion razon producto marca presupuesto total_primera brecha revisadas validas leido_del_titulo
busquedas_extra consultas tokens_entrada tokens_salida segundos_modelo costo_usd alternativa
complementos""".split())  # las dos últimas: conteos de PriceX 3.0

SECRETOS = [
    ("una clave de Google", re.compile(r"AIza[0-9A-Za-z_\-]{35}")),
    ("una llave privada", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----")),
    ("un token de GitHub", re.compile(r"\bgh[pousr]_[0-9A-Za-z]{36,}")),
    ("una clave de API con formato sk-", re.compile(r"\bsk-[0-9A-Za-z_\-]{32,}")),
]
EXTENSIONES_BINARIAS = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico", ".pdf", ".zip", ".gz", ".mp4", ".mov",
                        ".mp3", ".wav", ".woff", ".woff2", ".ttf", ".otf", ".pyc", ".xlsx", ".pbix", ".parquet"}


def lectura(etiqueta, valor):
    return {"etiqueta": etiqueta, "valor": valor}


def como_texto(lecturas):
    return "\n".join(f"- {l['etiqueta']}: {l['valor']}" for l in lecturas)


def _num(valor):
    try:
        return float(str(valor).replace(",", "."))
    except (TypeError, ValueError):
        return 0.0


def _percentil(valores, p):
    """Percentil por rango más cercano: el valor por debajo del cual queda la fracción p de los datos."""
    orden = sorted(valores)
    return orden[max(0, math.ceil(p * len(orden)) - 1)] if orden else None


def _pesos(valor):
    return f"${numero(valor)}"


def _ventana(filas, ahora, dias, desde=0):
    fin = ahora - timedelta(days=desde)
    inicio = fin - timedelta(days=dias)
    return [f for f in filas if inicio < f["_momento"] <= fin]


def _bonito(clave):
    return str(clave or "sin producto").replace("_", " ")


def _hora(h):
    return f"{h % 12 or 12} " + ("a. m." if h < 12 else "p. m.")


# ------------------------------------------------------------------ Mediciones con el uso real

def pulso(filas, ahora):
    """Lo que leen todas: el uso de la última semana frente a la anterior."""
    if filas is None:
        return [lectura("Uso real de la página en vivo", SIN_HOJA)]
    semana, previa = _ventana(filas, ahora, 7), _ventana(filas, ahora, 7, desde=7)
    sesiones = len({f.get("sesion") for f in semana if f.get("sesion")})
    return [lectura("Uso real de la página en vivo, últimos 7 días",
                    f"{plural(len(semana), 'mensaje', 'mensajes')} en {plural(sesiones, 'sesión', 'sesiones')} "
                    f"(la semana anterior: {plural(len(previa), 'mensaje', 'mensajes')})")]


def producto(filas, ahora):
    if filas is None:
        return [lectura("Embudo de compra", SIN_HOJA)]
    f = _ventana(filas, ahora, config.DIAS_DE_USO)
    n = len(f)
    if not n:
        return [lectura("Embudo de los últimos 30 días", "ningún mensaje de visitantes")]
    entendidos = [x for x in f if x.get("producto")]
    buscados = [x for x in f if x.get("accion") == "recomendar"]
    con_opciones = [x for x in buscados if x.get("situacion") == "recomendar"]
    preguntas = [x for x in f if x.get("accion") in ("preguntar", "aclarar")]
    final = (f"{len(con_opciones)} con opciones que cumplen todo ({porcentaje(len(con_opciones), len(buscados))} % "
             "de los que se buscaron)") if buscados else "ninguno llegó a buscar"
    lecturas = [
        lectura("Embudo de los últimos 30 días",
                f"{n} mensajes; {len(entendidos)} con un producto entendido ({porcentaje(len(entendidos), n)} %); "
                f"{len(buscados)} con datos suficientes para buscar ({porcentaje(len(buscados), n)} %); {final}"),
        lectura("Preguntas o aclaraciones antes de recomendar",
                f"{len(preguntas)} de {n} mensajes ({porcentaje(len(preguntas), n)} %)"),
    ]
    pedidos = Counter(_bonito(x["producto"]) for x in entendidos).most_common(5)
    if pedidos:
        lecturas.append(lectura("Lo más pedido", ", ".join(f"{p} ({c})" for p, c in pedidos)))
    sin_atender, brechas = Counter(), defaultdict(list)
    for x in buscados:
        if x.get("situacion") in SITUACIONES:
            clave = (_bonito(x.get("producto")), x["situacion"])
            sin_atender[clave] += 1
            if _num(x.get("brecha")) > 0:
                brechas[clave].append(_num(x["brecha"]))
    if sin_atender:
        partes = []
        for (p, s), c in sin_atender.most_common(3):
            texto = f"{p}, {SITUACIONES[s]}: {c}"
            if brechas[(p, s)]:
                texto += f" (le faltaban en la mitad de los casos {_pesos(statistics.median(brechas[(p, s)]))} o más)"
            partes.append(texto)
        lecturas.append(lectura("Demanda sin atender", "; ".join(partes)))
    motivos = _motivos(f)
    if motivos:
        lecturas.append(lectura("Por qué se descartaron publicaciones",
                                ", ".join(f"{m} ({numero(c)})" for m, c in motivos[:3])))
    return lecturas


def _motivos(f):
    cuenta = Counter()
    for x in f:
        for clave, texto in MOTIVOS.items():
            cuenta[texto] += int(_num(x.get(f"descartes_{clave}")))
    return [(m, c) for m, c in cuenta.most_common() if c]


def tecnologia(filas, ahora):
    if filas is None:
        return [lectura("Costo y tiempo de respuesta en uso real", SIN_HOJA)]
    f = _ventana(filas, ahora, config.DIAS_DE_USO)
    n = len(f)
    if not n:
        return [lectura("Uso real de los últimos 30 días", "ningún mensaje de visitantes")]
    con_ia = [x for x in f if _num(x.get("consultas")) > 0]
    lecturas = [lectura("Mensajes atendidos con IA en 30 días", f"{len(con_ia)} de {n}")]
    if con_ia:
        costos = [_num(x.get("costo_usd")) for x in con_ia]
        segundos = [_num(x.get("segundos_modelo")) for x in con_ia]
        consultas = [_num(x.get("consultas")) for x in con_ia]
        lecturas += [
            lectura("Costo por mensaje con IA", f"promedio {dolares(statistics.mean(costos))}, mediana "
                    f"{dolares(statistics.median(costos))}; el 90 % costó {dolares(_percentil(costos, 0.9))} o menos"),
            lectura("Tiempo de respuesta del modelo", f"mediana {numero(statistics.median(segundos), 1)} s; el 90 % "
                    f"tardó {numero(_percentil(segundos, 0.9), 1)} s o menos"),
            lectura("Consultas al modelo por mensaje", f"{numero(statistics.mean(consultas), 1)} en promedio"),
        ]
    sin_ia = sum(str(x.get("version")) == "sin IA" for x in f)
    lecturas.append(lectura("Mensajes atendidos sin IA (cuota agotada o límite de la visita)", f"{sin_ia} de {n}"))
    usos, fallos = Counter(), Counter()
    for x in f:
        for clave in x:
            for resultado in RESULTADOS_AGENTE:
                if clave.endswith("_" + resultado):
                    agente = clave[: -len(resultado) - 1]
                    usos[agente] += int(_num(x.get(clave)))
                    if resultado == "fallo":
                        fallos[agente] += int(_num(x.get(clave)))
    if usos:
        partes = [f"{AGENTES.get(a, _bonito(a))}: {fallos[a]} de {usos[a]} ({porcentaje(fallos[a], usos[a])} %)"
                  for a in sorted(usos, key=lambda a: -usos[a]) if usos[a]]
        lecturas.append(lectura("Fallos de los agentes de IA", "; ".join(partes)))
    return lecturas


def monetizacion(filas, ahora):
    if filas is None:
        return [lectura("Momentos de compra en uso real", SIN_HOJA)]
    f = _ventana(filas, ahora, config.DIAS_DE_USO)
    if not f:
        return [lectura("Uso real de los últimos 30 días", "ningún mensaje de visitantes")]
    con_opciones = [x for x in f if x.get("accion") == "recomendar" and x.get("situacion") == "recomendar"]
    lecturas = [lectura("Mensajes que mostraron opciones para comprar en 30 días", f"{len(con_opciones)} de {len(f)}")]
    con_presupuesto = [x for x in f if x.get("accion") == "recomendar" and _num(x.get("presupuesto")) > 0]
    if con_presupuesto:
        mediana = statistics.median(_num(x["presupuesto"]) for x in con_presupuesto)
        lecturas.append(lectura("Presupuesto que declaran los visitantes",
                                f"mediana {_pesos(mediana)} en {plural(len(con_presupuesto), 'pedido', 'pedidos')} con "
                                "presupuesto"))
        por_producto = defaultdict(list)
        for x in con_presupuesto:
            por_producto[_bonito(x.get("producto"))].append(_num(x["presupuesto"]))
        top = sorted(por_producto.items(), key=lambda kv: -len(kv[1]))[:3]
        lecturas.append(lectura("Presupuesto mediano por producto", "; ".join(
            f"{p}: {_pesos(statistics.median(v))} ({plural(len(v), 'pedido', 'pedidos')})" for p, v in top)))
        costos = [_num(x.get("costo_usd")) for x in f if _num(x.get("consultas")) > 0]
        if costos and statistics.mean(costos) > 0:
            comision = mediana * config.COMISION_SUPUESTA
            mensajes = comision / (statistics.mean(costos) * config.DOLAR_EN_PESOS)
            lecturas.append(lectura(
                "Cuánto pagaría una venta",
                f"con el presupuesto mediano declarado y una comisión de {numero(config.COMISION_SUPUESTA * 100)} % "
                f"(supuesto del caso de negocio, no medido), una venta dejaría {_pesos(comision)}, que pagan "
                f"{numero(mensajes)} mensajes al costo promedio medido"))
    return lecturas


def marketing(filas, ahora, repo_info):
    lecturas = []
    if filas is None:
        lecturas.append(lectura("Visitas a la página en vivo", SIN_HOJA))
    else:
        f = _ventana(filas, ahora, config.DIAS_DE_USO)
        por_sesion = Counter(x.get("sesion") for x in f if x.get("sesion"))
        dias = {x["_momento"].astimezone(BOGOTA).date() for x in f}
        lecturas.append(lectura("Visitas de los últimos 30 días",
                                f"{plural(len(por_sesion), 'sesión', 'sesiones')}, con visitas en {len(dias)} de 30 días"))
        semanas = [len(_ventana(filas, ahora, 7, desde=7 * k)) for k in (3, 2, 1, 0)]
        lecturas.append(lectura("Mensajes por semana, de la más antigua a la más reciente",
                                ", ".join(str(s) for s in semanas)))
        if por_sesion:
            largos = sum(1 for c in por_sesion.values() if c >= 2)
            lecturas.append(lectura("Mensajes por sesión", f"mediana {numero(statistics.median(por_sesion.values()), 1)}; "
                                    f"{porcentaje(largos, len(por_sesion))} % de las sesiones escribió 2 o más"))
            horas = Counter(x["_momento"].astimezone(BOGOTA).hour for x in f).most_common(1)
            if horas:
                lecturas.append(lectura("Hora con más mensajes (hora de Colombia)",
                                        f"{_hora(horas[0][0])}, con {horas[0][1]} mensajes"))
    if repo_info:
        lecturas.append(lectura("El repositorio de PriceX en GitHub",
                                f"{plural(repo_info['estrellas'], 'estrella', 'estrellas')}, "
                                f"{plural(repo_info['forks'], 'copia (fork)', 'copias (forks)')} y "
                                f"{plural(repo_info['seguidores'], 'persona siguiéndolo', 'personas siguiéndolo')}"))
    else:
        lecturas.append(lectura("El repositorio de PriceX en GitHub", "no se pudo consultar hoy"))
    return lecturas


# ------------------------------------------------------------------ Revisiones reales sobre el código

def buscar_secretos(carpeta):
    """(hallazgos, archivos revisados). Cada hallazgo dice qué tipo de dato y dónde, nunca el dato."""
    hallazgos, revisados = [], 0
    for raiz, carpetas, archivos in os.walk(carpeta):
        carpetas[:] = [c for c in carpetas if c not in {".git", "node_modules", "__pycache__", ".venv"}]
        for nombre in archivos:
            ruta = os.path.join(raiz, nombre)
            if os.path.splitext(nombre)[1].lower() in EXTENSIONES_BINARIAS or os.path.getsize(ruta) > 2_000_000:
                continue
            try:
                with open(ruta, encoding="utf-8", errors="ignore") as archivo:
                    lineas = archivo.read().splitlines()
            except OSError:
                continue
            revisados += 1
            relativa = os.path.relpath(ruta, carpeta)
            for i, linea in enumerate(lineas, 1):
                for tipo, patron in SECRETOS:
                    if patron.search(linea):
                        hallazgos.append(f"{tipo} en {relativa}, línea {i}")
    return hallazgos, revisados


def gobernanza(filas, encabezado, ahora, carpeta):
    lecturas = []
    if encabezado is not None:
        raras = [c for c in encabezado if c not in COLUMNAS_ESTRUCTURADAS and not c.startswith("descartes_")
                 and not re.fullmatch(r"[a-z_]+_(usado|sin_cambios|rechazado|fallo)", c)]
        texto = f"{len(encabezado)} columnas; {len(raras)} fuera de la lista de datos estructurados de PriceX"
        if raras:
            texto += " (" + ", ".join(raras[:5]) + ")"
        lecturas.append(lectura("Columnas de la hoja de uso", texto))
    else:
        lecturas.append(lectura("Columnas de la hoja de uso", SIN_HOJA))
    if filas is not None:
        f = _ventana(filas, ahora, config.DIAS_DE_USO)
        sospechosas = sum(int(_num(x.get("descartes_texto_sospechoso"))) for x in f)
        lecturas.append(lectura("Publicaciones con instrucciones escondidas que la regla 0 dejó fuera en uso real "
                                "(30 días)", numero(sospechosas)))
    hallazgos, revisados = buscar_secretos(carpeta)
    texto = f"{len(hallazgos)} posibles hallazgos en {numero(revisados)} archivos revisados"
    if hallazgos:
        texto += ": " + "; ".join(hallazgos[:5])
    lecturas.append(lectura("Claves o credenciales escritas en el código de PriceX", texto))
    readme = (carpeta / "README.md").read_text(encoding="utf-8") if (carpeta / "README.md").exists() else ""
    lecturas.append(lectura("El README dice que no está afiliado a Mercado Libre",
                            "sí" if "no afiliado a mercado libre" in normalizar(readme) else "no"))
    ignorados = (carpeta / ".gitignore").read_text(encoding="utf-8") if (carpeta / ".gitignore").exists() else ""
    lecturas.append(lectura("El .gitignore excluye el archivo de secretos de Streamlit",
                            "sí" if "secrets.toml" in ignorados else "no"))
    return lecturas


def medir(filas, encabezado, ahora, carpeta, repo_info):
    """{comun: [...], vp_id: [...]} con lo que mide cada vicepresidencia."""
    return {"comun": pulso(filas, ahora), "monetizacion": monetizacion(filas, ahora),
            "producto": producto(filas, ahora), "tecnologia": tecnologia(filas, ahora),
            "gobernanza": gobernanza(filas, encabezado, ahora, carpeta),
            "marketing": marketing(filas, ahora, repo_info)}
