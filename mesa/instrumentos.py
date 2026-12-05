"""Lo que mide cada vicepresidencia antes de proponer.

Cada medición sale de datos reales: la hoja de inscritos del piloto (que el chat llena por WhatsApp) y el código del
repositorio del proyecto. Si falta una fuente, la medición lo dice; nunca se rellena con un número inventado. Las
dos cifras que no se miden se rotulan como supuestos: el precio de referencia del gramo, que viene del código del
chat, y la comisión que el README del proyecto usa para su caso de negocio.

El acta es pública, así que de la hoja solo salen totales y porcentajes, y solo se muestra cómo se repartieron las
respuestas de una pregunta si hay al menos config.MINIMO_PARA_DETALLE. Nunca salen nombres, teléfonos ni municipios.
"""
import os
import re
from collections import Counter
from datetime import timedelta

from . import config
from .expediente import constantes
from .texto import normalizar, numero, plural, porcentaje

SIN_HOJA = "sin datos: la hoja de inscritos del piloto no está conectada"
PERFILES_MINEROS = {"Minero con título", "Minero en formalización", "Barequero o subsistencia",
                    "Asociación o cooperativa"}
SECRETOS = [
    ("una clave de Google", re.compile(r"AIza[0-9A-Za-z_\-]{35}")),
    ("una llave privada", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----")),
    ("un token de GitHub", re.compile(r"\bgh[pousr]_[0-9A-Za-z]{36,}")),
    ("una clave de API con formato sk-", re.compile(r"\bsk-[0-9A-Za-z_\-]{32,}")),
    ("un token de Meta", re.compile(r"\bEAA[0-9A-Za-z]{60,}")),
]
EXTENSIONES_BINARIAS = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico", ".pdf", ".zip", ".gz", ".mp4", ".mov",
                        ".mp3", ".wav", ".woff", ".woff2", ".ttf", ".otf", ".pyc", ".xlsx", ".pbix", ".parquet"}
ATENDIDA = {"hecho", "hecha", "atendida", "atendido", "borrado", "borrados", "cerrada", "cerrado", "listo", "lista"}


def lectura(etiqueta, valor):
    return {"etiqueta": etiqueta, "valor": valor}


def como_texto(lecturas):
    return "\n".join(f"- {l['etiqueta']}: {l['valor']}" for l in lecturas)


def _pesos(valor):
    return f"${numero(valor)}"


def _filas(datos, pestaña):
    return (datos or {}).get("filas", {}).get(pestaña) or []


def _ventana(filas, ahora, dias, desde=0):
    fin = ahora - timedelta(days=desde)
    inicio = fin - timedelta(days=dias)
    return [f for f in filas if f.get("_momento") and inicio < f["_momento"] <= fin]


def _reparto(valores, sufijo=""):
    """«Sí: 4, Depende: 2» solo si hay suficientes respuestas; si no, cuántas hay y por qué no se detallan."""
    valores = [str(v).strip() for v in valores if str(v).strip()]
    n = len(valores)
    if not n:
        return "nadie ha respondido todavía"
    if n < config.MINIMO_PARA_DETALLE:
        return (f"{plural(n, 'respuesta', 'respuestas')}; con menos de {config.MINIMO_PARA_DETALLE} no se muestra cómo "
                "se repartieron")
    partes = [f"{v}: {c} ({porcentaje(c, n)} %)" for v, c in Counter(valores).most_common()]
    return f"{n} respuestas{sufijo}: " + "; ".join(partes)


def piso_en_gramos(texto):
    """El mínimo de un rango que marcó una persona, en gramos: «De 35 a 100 g» -> 35, «Más de 2 kg» -> 2000,
    «Menos de 35 g» -> 0. None si no dijo («Prefiero no decir»)."""
    t = normalizar(texto)
    if not t or "prefiero" in t:
        return None
    if t.startswith("menos"):
        return 0.0
    numeros = re.findall(r"(\d+(?:[.,]\d+)?)\s*(kg|g)?\b", t)
    if not numeros:
        return None
    valor, unidad = numeros[0]
    unidad = unidad or next((u for _, u in numeros[1:] if u), "g")
    gramos = float(valor.replace(",", "."))
    return gramos * 1000 if unidad == "kg" else gramos


def _gramos_texto(g):
    return f"{numero(g / 1000, 1)} kg" if g >= 1000 else f"{numero(g)} g"


def comision_del_readme(carpeta):
    """(fracción, texto) de la comisión que el README usa como supuesto de su caso de negocio, o (None, None)."""
    readme = carpeta / "README.md"
    texto = readme.read_text(encoding="utf-8") if readme.exists() else ""
    m = re.search(r"comisi[oó]n de ([\d]+(?:[.,]\d+)?)\s*%", texto)
    if not m:
        return None, None
    return float(m.group(1).replace(",", ".")) / 100, f"{m.group(1)} %"


def _perfiles_mineros(carpeta):
    leidos = constantes(carpeta / "bot" / "hoja.py", {"PERFILES_MINEROS"}).get("PERFILES_MINEROS")
    return set(leidos) if leidos else PERFILES_MINEROS


# ------------------------------------------------------------------ Mediciones con la hoja de inscritos

def pulso(datos, ahora):
    """Lo que leen todas: los inscritos al piloto, la última semana frente a la anterior."""
    if datos is None:
        return [lectura("Inscritos al piloto", SIN_HOJA)]
    inscritos = _filas(datos, "inscritos")
    semana, previa = _ventana(inscritos, ahora, 7), _ventana(inscritos, ahora, 7, desde=7)
    return [lectura("Inscritos al piloto", f"{plural(len(inscritos), 'persona', 'personas')} en total; "
                                           f"{len(semana)} en los últimos 7 días (la semana anterior: {len(previa)})")]


def producto(datos, ahora, carpeta):
    if datos is None:
        return [lectura("Inscritos por perfil", SIN_HOJA)]
    inscritos = _filas(datos, "inscritos")
    if not inscritos:
        return [lectura("Inscritos por perfil", "todavía no hay inscritos")]
    perfiles = Counter(str(f.get("perfil") or "sin perfil") for f in inscritos)
    lecturas = [lectura("Inscritos por perfil", "; ".join(f"{p}: {c}" for p, c in perfiles.most_common()))]
    mineros = [f for f in inscritos if f.get("perfil") in _perfiles_mineros(carpeta)]
    lecturas.append(lectura("Mineros y asociaciones inscritos", str(len(mineros))))
    if mineros:
        lecturas += [lectura("Cómo les pagan hoy el oro", _reparto(f.get("pago") for f in mineros)),
                     lectura("Les han negado cuenta o crédito por ser mineros", _reparto(f.get("negado") for f in mineros)),
                     lectura("Para qué usarían el crédito", _reparto(f.get("credito_para") for f in mineros))]
    return lecturas


def monetizacion(datos, ahora, carpeta):
    if datos is None:
        return [lectura("Quién podría pagar, entre los inscritos", SIN_HOJA)]
    inscritos = _filas(datos, "inscritos")
    perfiles = Counter(str(f.get("perfil") or "") for f in inscritos)
    asociados = sum(int(f["asociados"]) for f in inscritos if str(f.get("asociados") or "").strip().isdigit())
    lecturas = [lectura("Quién podría pagar, entre los inscritos",
                        f"compradores de oro: {perfiles['Comprador de oro']}; entidades financieras: "
                        f"{perfiles['Entidad financiera']}; asociaciones o cooperativas: "
                        f"{perfiles['Asociación o cooperativa']}"
                        + (f" (dicen representar a {numero(asociados)} mineros)" if asociados else "")
                        + f"; inversionistas o socios: {perfiles['Inversionista o socio']}")]
    compradores = [f for f in inscritos if f.get("perfil") == "Comprador de oro"]
    if compradores:
        lecturas.append(lectura("A los compradores, ¿les sirve recibir cada lote con el origen verificado?",
                                _reparto(f.get("origen_util") for f in compradores)))
        pisos = [g for g in (piso_en_gramos(f.get("compra_mes")) for f in compradores) if g is not None]
        if len(pisos) >= config.MINIMO_PARA_DETALLE:
            lecturas.append(lectura("Oro que compran al mes los compradores inscritos, sumando el mínimo de cada rango",
                                    f"{_gramos_texto(sum(pisos))} (un piso, no un promedio)"))
    financieras = [f for f in inscritos if f.get("perfil") == "Entidad financiera"]
    if financieras:
        lecturas.append(lectura("A las entidades financieras, ¿atienden hoy a mineros?",
                                _reparto(f.get("atiende_mineros") for f in financieras)))
    mineros = [f for f in inscritos if f.get("perfil") in _perfiles_mineros(carpeta)]
    pisos = [g for g in (piso_en_gramos(f.get("gramos_mes")) for f in mineros) if g is not None]
    if len(pisos) >= config.MINIMO_PARA_DETALLE:
        total = sum(pisos)
        texto = f"{_gramos_texto(total)} al mes entre {plural(len(pisos), 'respuesta', 'respuestas')}"
        precio = constantes(carpeta / "bot" / "reparto.py", {"PRECIO_GRAMO"}).get("PRECIO_GRAMO")
        comision, comision_texto = comision_del_readme(carpeta)
        if isinstance(precio, (int, float)) and total:
            texto += f", unos {_pesos(total * precio)} a {_pesos(precio)} el gramo (precio de referencia del chat)"
            if comision:
                texto += (f"; con la comisión de {comision_texto} que el README usa como supuesto, dejarían "
                          f"{_pesos(total * precio * comision)} al mes. Es un piso, no un pronóstico")
        lecturas.append(lectura("Oro que venden al mes los mineros inscritos, sumando el mínimo de cada rango", texto))
    elif mineros:
        lecturas.append(lectura("Oro que venden al mes los mineros inscritos",
                                f"{plural(len(pisos), 'respuesta', 'respuestas')} con rango; con menos de "
                                f"{config.MINIMO_PARA_DETALLE} no se suma"))
    return lecturas


def tecnologia(datos, ahora, carpeta):
    lecturas = []
    if datos is None:
        lecturas.append(lectura("Personas atendidas por el chat", SIN_HOJA))
    else:
        mensajes = _filas(datos, "mensajes")
        recientes = _ventana(mensajes, ahora, config.DIAS_DE_USO)
        lecturas.append(lectura("Mensajes que el chat le pasó al equipo (atención humana) en 30 días",
                                f"{len(recientes)} (en total: {len(mensajes)})"))
    pruebas = carpeta / "pruebas"
    n = 0
    if pruebas.is_dir():
        for archivo in pruebas.glob("*.py"):
            n += len(re.findall(r"(?m)^\s*def test_", archivo.read_text(encoding="utf-8", errors="ignore")))
    lecturas.append(lectura("Pruebas automáticas del chat en el repositorio", f"{n} en pruebas/"))
    return lecturas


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


def gobernanza(datos, ahora, carpeta):
    lecturas = []
    columnas = constantes(carpeta / "bot" / "hoja.py", {"COLUMNAS"}).get("COLUMNAS") or {}
    if datos is None:
        lecturas.append(lectura("Autorización de datos de los inscritos", SIN_HOJA))
    else:
        inscritos = _filas(datos, "inscritos")
        sin = sum(1 for f in inscritos if not str(f.get("autorizacion") or "").strip())
        lecturas.append(lectura("Inscritos sin autorización de datos registrada", f"{sin} de {len(inscritos)}"))
        solicitudes = _filas(datos, "solicitudes")
        abiertas = sum(1 for f in solicitudes if normalizar(f.get("estado")) not in ATENDIDA)
        lecturas.append(lectura("Pedidos de borrar datos (Ley 1581 de 2012)",
                                f"{len(solicitudes)} en total; {abiertas} sin marcar como atendidos"))
        encabezado = datos.get("encabezados", {}).get("inscritos") or []
        if columnas.get("inscritos") and encabezado:
            raras = [c for c in encabezado if c not in columnas["inscritos"]]
            lecturas.append(lectura("Columnas de la hoja de inscritos",
                                    f"{len(encabezado)}; {len(raras)} que el código del chat no declara"
                                    + (" (" + ", ".join(raras[:5]) + ")" if raras else "")))
    hallazgos, revisados = buscar_secretos(carpeta)
    texto = f"{len(hallazgos)} posibles hallazgos en {numero(revisados)} archivos revisados"
    if hallazgos:
        texto += ": " + "; ".join(hallazgos[:5])
    lecturas.append(lectura("Claves o credenciales escritas en el código del proyecto", texto))
    lecturas.append(lectura("La política de datos está publicada en docs/privacidad.html",
                            "sí" if (carpeta / "docs" / "privacidad.html").exists() else "no"))
    readme = (carpeta / "README.md").read_text(encoding="utf-8") if (carpeta / "README.md").exists() else ""
    lecturas.append(lectura("El README dice que el proyecto no recibe depósitos ni presta plata propia",
                            "sí" if "no recibe depositos ni presta plata propia" in normalizar(readme) else "no"))
    return lecturas


def marketing(datos, ahora, repo_info):
    lecturas = []
    if datos is None:
        lecturas.append(lectura("Inscritos por semana", SIN_HOJA))
    else:
        inscritos = _filas(datos, "inscritos")
        semanas = [len(_ventana(inscritos, ahora, 7, desde=7 * k)) for k in (3, 2, 1, 0)]
        lecturas.append(lectura("Inscritos por semana, de la más antigua a la más reciente",
                                ", ".join(str(s) for s in semanas)))
        nuevos = _ventana(inscritos, ahora, config.DIAS_DE_USO)
        if nuevos:
            perfiles = Counter(str(f.get("perfil") or "sin perfil") for f in nuevos)
            lecturas.append(lectura("Perfiles de los inscritos de los últimos 30 días",
                                    "; ".join(f"{p}: {c}" for p, c in perfiles.most_common())))
        aliados = [f for f in inscritos if f.get("perfil") not in PERFILES_MINEROS]
        lecturas.append(lectura("Aliados posibles inscritos (compradores, entidades, gremios, inversionistas y otros)",
                                str(len(aliados))))
    if repo_info:
        lecturas.append(lectura("El repositorio del proyecto en GitHub",
                                f"{plural(repo_info['estrellas'], 'estrella', 'estrellas')}, "
                                f"{plural(repo_info['forks'], 'copia (fork)', 'copias (forks)')} y "
                                f"{plural(repo_info['seguidores'], 'persona siguiéndolo', 'personas siguiéndolo')}"))
    else:
        lecturas.append(lectura("El repositorio del proyecto en GitHub", "no se pudo consultar hoy"))
    return lecturas


def medir(datos, ahora, carpeta, repo_info):
    """{comun: [...], vp_id: [...]} con lo que mide cada vicepresidencia."""
    return {"comun": pulso(datos, ahora), "monetizacion": monetizacion(datos, ahora, carpeta),
            "producto": producto(datos, ahora, carpeta), "tecnologia": tecnologia(datos, ahora, carpeta),
            "gobernanza": gobernanza(datos, ahora, carpeta), "marketing": marketing(datos, ahora, repo_info)}
