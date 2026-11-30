"""El expediente del producto: lo que la mesa lee del repositorio real de PriceX en cada sesión.

Nada de esto lo escribe la mesa ni lo escribió nadie para ella: sale de los archivos del producto tal como están ese
día (el README, el resumen de la última corrida medida con Gemini, los límites de la página en vivo y los últimos
cambios del código). Si el repositorio no está, la sesión no se hace.
"""
import json
import re
import subprocess
from datetime import date

from .texto import fecha_corta, numero
from .vps import SECCIONES, SECCIONES_COMUNES

MAX_SECCION = 7000


class SinProducto(RuntimeError):
    pass


def secciones_readme(texto):
    """(preámbulo, {número o título: (título, cuerpo)}) de un README con secciones «## 1. Título»."""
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


def resultados_medidos(carpeta):
    """El resumen de la corrida más reciente con Gemini, tal como lo guardó PriceX."""
    archivo = carpeta / "resultados" / "gemini" / "resumen.json"
    if not archivo.exists():
        return None, []
    datos = json.loads(archivo.read_text(encoding="utf-8"))
    lineas = []
    for nombre, r in (datos.get("resumenes") or {}).items():
        if not r.get("recomendables"):
            continue
        linea = (f"- {nombre}: mejor opción en el primer puesto en {r.get('top1')} de {r.get('recomendables')}, "
                 f"errores graves {r.get('graves')}")
        if r.get("segundos_mediana"):
            linea += f", tiempo típico {numero(r['segundos_mediana'], 2)} s"
        lineas.append(linea)
    return datos.get("fecha_corrida"), lineas


def limites(carpeta):
    """Los límites de uso de la página en vivo, leídos de app.py."""
    archivo = carpeta / "app.py"
    if not archivo.exists():
        return {}
    texto = archivo.read_text(encoding="utf-8")
    return {m.group(1): int(m.group(2).replace("_", "")) for m in
            re.finditer(r"(?m)^(MAX_[A-Z_]+)\s*=\s*(\d[\d_]*)", texto)}


def leer(carpeta, repositorio):
    """(expediente por vicepresidencia, procedencia). Lanza SinProducto si no está el repositorio real."""
    readme = carpeta / "README.md"
    if not readme.exists():
        raise SinProducto(f"No encontré el repositorio de {repositorio} en «{carpeta.name}/». El flujo diario lo "
                          "descarga antes de cada sesión; sin él, la mesa no sesiona.")
    preambulo, secciones = secciones_readme(readme.read_text(encoding="utf-8"))
    sha, fecha_commit = (git(carpeta, "log", "-1", "--format=%H|%cs") or "|").split("|")
    commits = [l.split("|", 2) for l in git(carpeta, "log", "-12", "--date=short", "--format=%ad|%h|%s").splitlines()
               if l.count("|") >= 2]
    fecha_corrida, resultados = resultados_medidos(carpeta)
    tope = limites(carpeta)

    encabezado = f"# Expediente de PriceX\nLeído hoy del repositorio {repositorio}"
    if sha:
        encabezado += f", versión {sha[:7]} del {fecha_corta(date.fromisoformat(fecha_commit))}"
    comunes = [encabezado + ".", _recortar(preambulo)]
    for n in SECCIONES_COMUNES:
        if n in secciones:
            comunes.append(f"## {secciones[n][0]}\n{_recortar(secciones[n][1])}")
    if resultados:
        cuando = f" ({fecha_corta(date.fromisoformat(fecha_corrida[:10]))})" if fecha_corrida else ""
        comunes.append(f"## Corrida más reciente con Gemini{cuando}, de resultados/gemini/resumen.json\n"
                       + "\n".join(resultados))
    if tope:
        nombres = {"MAX_MENSAJES_SESION": "mensajes con IA por visita", "MAX_MENSAJES_DIA": "mensajes con IA al día "
                   "entre todos los visitantes", "MAX_CARACTERES": "caracteres por mensaje"}
        comunes.append("## Límites de la página en vivo, de app.py\n" + "\n".join(
            f"- {nombres.get(k, k)}: {numero(v)}" for k, v in tope.items()))
    if commits:
        comunes.append("## Últimos cambios en el código (git log)\n" + "\n".join(
            f"- {fecha_corta(date.fromisoformat(f))}: {mensaje}" for f, _, mensaje in commits))

    por_vp = {}
    for vp_id, numeros in SECCIONES.items():
        propias = [f"## {secciones[n][0]}\n{_recortar(secciones[n][1])}" for n in numeros if n in secciones]
        por_vp[vp_id] = "\n\n".join(comunes + propias)
    procedencia = {"repositorio": repositorio, "commit": sha[:7] if sha else None, "fecha_commit": fecha_commit or None,
                   "commits_leidos": len(commits), "fecha_corrida": fecha_corrida,
                   "secciones": sorted(set(SECCIONES_COMUNES + [n for ns in SECCIONES.values() for n in ns]) & set(secciones))}
    return por_vp, procedencia
