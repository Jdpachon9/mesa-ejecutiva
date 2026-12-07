"""El expediente del producto: lo que la mesa lee del repositorio real del proyecto en cada sesión.

Nada de esto lo escribe la mesa ni lo escribió nadie para ella: sale de los archivos del proyecto tal como están ese
día. Del README, las secciones que le tocan a cada vicepresidencia; del código, las reglas de reparto de cada venta,
lo que el chat responde sobre costos y dinero, y los límites del chat; y de git, los últimos cambios. El código se lee
como texto (con ast), sin ejecutarlo. Si el repositorio no está, la sesión no se hace.
"""
import ast
import re
import subprocess
from datetime import date

from .texto import fecha_corta, numero
from .vps import SECCIONES, SECCIONES_COMUNES

MAX_SECCION = 7000


class SinProducto(RuntimeError):
    pass


def secciones_readme(texto):
    """(preámbulo, {número o título: (título, cuerpo)}) de un README con secciones «## Título» o «## 1. Título»."""
    partes = re.split(r"(?m)^## (.+)$", texto)
    secciones = {}
    for i in range(1, len(partes), 2):
        titulo = partes[i].strip()
        numero_ = re.match(r"(\d+)\.", titulo)
        secciones[numero_.group(1) if numero_ else titulo] = (titulo, partes[i + 1].strip())
    return partes[0].strip(), secciones


def _recortar(texto, maximo=MAX_SECCION):
    return texto if len(texto) <= maximo else texto[:maximo].rsplit("\n", 1)[0] + "\n[…]"


def git(carpeta, *argumentos):
    try:
        r = subprocess.run(["git", "-C", str(carpeta), *argumentos], capture_output=True, text=True, timeout=20)
    except (OSError, subprocess.SubprocessError):
        return ""
    return r.stdout.strip() if r.returncode == 0 else ""


def constantes(ruta, nombres):
    """Las constantes de un archivo de Python, leídas sin ejecutarlo. Las que no sean literales se ignoran."""
    try:
        arbol = ast.parse(ruta.read_text(encoding="utf-8"))
    except (OSError, SyntaxError, ValueError):
        return {}
    valores = {}
    for nodo in arbol.body:
        if isinstance(nodo, ast.Assign):
            objetivos = [o.id for o in nodo.targets if isinstance(o, ast.Name)]
        elif isinstance(nodo, ast.AnnAssign) and isinstance(nodo.target, ast.Name) and nodo.value is not None:
            objetivos = [nodo.target.id]
        else:
            continue
        for nombre in objetivos:
            if nombre in nombres:
                try:
                    valores[nombre] = ast.literal_eval(nodo.value)
                except (ValueError, SyntaxError):
                    pass
    return valores


def _porcentaje(valor):
    return f"{numero(valor, 0 if float(valor).is_integer() else 1)} %"


def _minerales(carpeta):
    """El catálogo de minerales del chat (bot/minerales.py): regalías, unidad y topes de subsistencia."""
    m = constantes(carpeta / "bot" / "minerales.py", {"MINERALES"}).get("MINERALES")
    return {k: v for k, v in m.items() if isinstance(v, dict)} if isinstance(m, dict) else {}


def reglas_de_reparto(carpeta):
    """Las cifras con las que el chat reparte cada venta: bot/reparto.py y, por mineral, bot/minerales.py."""
    c = constantes(carpeta / "bot" / "reparto.py",
                   {"PRECIO_GRAMO", "TASAS", "FONDO", "CUOTA", "TOPE_MES_BAREQUERO", "TOPE_ANIO_BAREQUERO",
                    "SUBCUENTA", "COMISION"})
    minerales = _minerales(carpeta)
    if not c and not minerales:
        return []
    lineas = []
    if isinstance(c.get("PRECIO_GRAMO"), (int, float)):
        lineas.append(f"- Precio de referencia del gramo de oro: ${numero(c['PRECIO_GRAMO'])}; los demás minerales se "
                      "simulan con el precio que escribe la persona" if minerales else
                      f"- Precio de referencia del gramo de oro: ${numero(c['PRECIO_GRAMO'])}")
    nombres = {"titular": "Minero con título", "barequero": "Barequero o minero de subsistencia"}
    rubros = {"regalias": "regalías", "fondo": "fondo de cierre", "cuota": "cuota del crédito"}
    tasas = c.get("TASAS") if isinstance(c.get("TASAS"), dict) else {}
    for tipo, t in tasas.items():
        if isinstance(t, dict):
            partes = [f"{rubros.get(k, k.replace('_', ' '))} {_porcentaje(v)}" for k, v in t.items()]
            lineas.append(f"- {nombres.get(tipo, tipo)}: {', '.join(partes)}")
    cuota = c.get("CUOTA") if isinstance(c.get("CUOTA"), dict) else {}
    if isinstance(c.get("FONDO"), (int, float)) and cuota:
        lineas.append(f"- Con título: fondo de cierre {_porcentaje(c['FONDO'])} y cuota del crédito "
                      f"{_porcentaje(cuota.get('titular', 0))}; minería de subsistencia: sin fondo de cierre y cuota "
                      f"del {_porcentaje(cuota.get('barequero', 0))}")
    regalias = [f"{str(m.get('nombre', k)).lower()} {_porcentaje(m['regalias'])}" for k, m in minerales.items()
                if isinstance(m.get("regalias"), (int, float))]
    if regalias:
        lineas.append("- Regalías según el mineral (Ley 141 de 1994): " + ", ".join(regalias))
    topes = [f"{str(m.get('nombre', k)).lower()} {numero(m['tope'][0])} y {numero(m['tope'][1])} {m.get('unidad', '')}"
             for k, m in minerales.items() if isinstance(m.get("tope"), (list, tuple)) and len(m["tope"]) == 2]
    if topes:
        lineas.append("- Topes de subsistencia al mes y al año (pasar el del mes deja la venta en revisión; pasar el "
                      "del año la bloquea): " + "; ".join(topes) + ". Los demás minerales no tienen minería de "
                      "subsistencia")
    if isinstance(c.get("SUBCUENTA"), (int, float)):
        lineas.append(f"- Del fondo de cierre, {_porcentaje(c['SUBCUENTA'] * 100)} va a la subcuenta del título y el "
                      "resto a la bolsa solidaria")
    if not topes and c.get("TOPE_MES_BAREQUERO") and c.get("TOPE_ANIO_BAREQUERO"):
        lineas.append(f"- Topes de subsistencia: {c['TOPE_MES_BAREQUERO']} g al mes (la venta queda en revisión) y "
                      f"{c['TOPE_ANIO_BAREQUERO']} g al año (se bloquea)")
    claves = {k for t in tasas.values() if isinstance(t, dict) for k in t}
    if (tasas or cuota) and not claves & {"comision", "plataforma", "tarifa", "servicio"} and "COMISION" not in c:
        lineas.append("- El reparto no tiene hoy un rubro para el proyecto: ninguna comisión sale de la venta del "
                      "minero")
    return ["## Reglas de reparto de cada venta, de bot/reparto.py y bot/minerales.py"] + lineas if lineas else []


def lo_que_dice_el_chat(carpeta):
    """Lo que el chat les responde a las personas sobre costos, dinero y crédito, de bot/textos.py."""
    c = constantes(carpeta / "bot" / "textos.py", {"FAQ", "FAQ_LISTA"})
    faq = c.get("FAQ") if isinstance(c.get("FAQ"), dict) else {}
    titulos = {f[0]: f[1] for f in c.get("FAQ_LISTA") or [] if isinstance(f, (list, tuple)) and len(f) >= 2}
    lineas = [f"- «{titulos.get(k, k)}»: «{' '.join(str(faq[k]).split())}»"
              for k in ("faq_costo", "faq_banco", "faq_credito", "faq_invertir") if k in faq]
    return ["## Lo que el chat responde sobre dinero, de bot/textos.py"] + lineas if lineas else []


def el_chat_por_dentro(carpeta):
    """Los límites y el modelo del chat, que deciden cuánto cuesta atender a cada persona."""
    textos = constantes(carpeta / "bot" / "textos.py", {"FICHA"})
    flujo = constantes(carpeta / "bot" / "flujo.py", {"MAX_POR_PERSONA", "MAX_IA_AL_DIA"})
    ia = constantes(carpeta / "bot" / "ia.py", {"MODELO", "MAX_CARACTERES_RESPUESTA"})
    lineas = []
    if ia.get("MODELO"):
        lineas.append(f"- Modelo de IA de las preguntas libres: {ia['MODELO']}")
    if isinstance(textos.get("FICHA"), str):
        n = len(textos["FICHA"])
        lineas.append(f"- La ficha que lee la IA en cada respuesta: {numero(n)} caracteres, unos {numero(round(n / 4, -2))} "
                      "tokens de entrada")
    if flujo.get("MAX_IA_AL_DIA"):
        lineas.append(f"- Respuestas con IA al día, entre todas las personas: {numero(flujo['MAX_IA_AL_DIA'])}")
    if flujo.get("MAX_POR_PERSONA"):
        lineas.append(f"- Mensajes por persona al día: {numero(flujo['MAX_POR_PERSONA'])}")
    lineas.append("- Las opciones del menú, la inscripción y las simulaciones las responde el código, sin IA")
    return ["## El chat por dentro, de bot/"] + lineas if len(lineas) > 1 else []


def _mismo_repositorio(carpeta, repositorio):
    """Si la carpeta es un clon de git, que sea del repositorio de la ficha (sin importar mayúsculas)."""
    origen = git(carpeta, "config", "--get", "remote.origin.url")
    if not origen or not repositorio:
        return True
    return origen.lower().rstrip("/").removesuffix(".git").endswith("/" + repositorio.lower())


def leer(carpeta, repositorio, nombre="el producto"):
    """(expediente por vicepresidencia, procedencia). Lanza SinProducto si no está el repositorio real."""
    readme = carpeta / "README.md"
    if not readme.exists():
        raise SinProducto(f"No encontré el repositorio de {repositorio} en «{carpeta.name}/». El flujo diario lo "
                          "descarga antes de cada sesión; sin él, la mesa no sesiona.")
    if not _mismo_repositorio(carpeta, repositorio):
        raise SinProducto(f"La carpeta «{carpeta.name}/» tiene otro repositorio, no {repositorio}. Revisa la variable "
                          "PRODUCTO_REPOSITORIO en Settings > Secrets and variables > Actions > Variables: bórrala o "
                          f"ponle {repositorio}.")
    preambulo, secciones = secciones_readme(readme.read_text(encoding="utf-8"))
    sha, fecha_commit = (git(carpeta, "log", "-1", "--format=%H|%cs") or "|").split("|")
    commits = [l.split("|", 2) for l in git(carpeta, "log", "-12", "--date=short", "--format=%ad|%h|%s").splitlines()
               if l.count("|") >= 2]
    reparto, dinero, por_dentro = reglas_de_reparto(carpeta), lo_que_dice_el_chat(carpeta), el_chat_por_dentro(carpeta)

    encabezado = f"# Expediente {'del ' + nombre[3:] if nombre.lower().startswith('el ') else 'de ' + nombre}\n" \
                 f"Leído hoy del repositorio {repositorio}"
    if sha:
        encabezado += f", versión {sha[:7]} del {fecha_corta(date.fromisoformat(fecha_commit))}"
    comunes = [encabezado + ".", _recortar(preambulo)]
    for n in SECCIONES_COMUNES:
        if n in secciones:
            comunes.append(f"## {secciones[n][0]}\n{_recortar(secciones[n][1])}")
    for bloque in (reparto, dinero, por_dentro):
        if bloque:
            comunes.append("\n".join(bloque))
    if commits:
        comunes.append("## Últimos cambios en el código (git log)\n" + "\n".join(
            f"- {fecha_corta(date.fromisoformat(f))}: {mensaje}" for f, _, mensaje in commits))

    por_vp = {}
    for vp_id, titulos in SECCIONES.items():
        propias = [f"## {secciones[n][0]}\n{_recortar(secciones[n][1])}" for n in titulos if n in secciones]
        por_vp[vp_id] = "\n\n".join(comunes + propias)
    leido = ["el README"]
    if reparto:
        leido.append("las reglas de reparto")
    if dinero:
        leido.append("lo que el chat responde sobre dinero")
    if por_dentro:
        leido.append("los límites del chat")
    procedencia = {"repositorio": repositorio, "commit": sha[:7] if sha else None, "fecha_commit": fecha_commit or None,
                   "commits_leidos": len(commits),
                   "que_leyo": ", ".join(leido[:-1]) + (" y " + leido[-1] if len(leido) > 1 else leido[0]),
                   "secciones": sorted(set(SECCIONES_COMUNES + [n for ns in SECCIONES.values() for n in ns])
                                       & set(secciones))}
    return por_vp, procedencia
