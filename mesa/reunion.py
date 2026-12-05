"""La reunión diaria. El director es código: lee el producto real, convoca a las cinco vicepresidencias, verifica lo
que traen, pide a Gobernanza que revise, calcula el puntaje, escribe el acta y abre el issue para decidir.

Uso: python -m mesa.reunion
Variables: GEMINI_API_KEY (obligatoria), HOJA_PILOTO_URL y HOJA_PILOTO_CUENTA (opcionales), GITHUB_TOKEN y
GITHUB_REPOSITORY (las pone GitHub Actions), MESA_FORZAR=true para una segunda sesión el mismo día.
"""
import json
import os
import sys
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from . import acta as actas
from . import config, decisiones, expediente, instrucciones, instrumentos, investigacion, uso, uso_producto
from .bandido import Bandido
from .github import GitHub, info_repo
from .llm import ErrorDelModelo, Gemini, JSONInvalido, costo
from .memoria import Memoria
from .producto import leer as leer_producto
from .propuesta import Incompleta, validar, validar_revision
from .puntaje import calcular
from .texto import de, dolares, fecha_larga, hora, numero
from .vps import POR_ID, REVISORA, VPS


def url_del_sitio():
    if os.environ.get("MESA_SITIO_URL"):
        return os.environ["MESA_SITIO_URL"].rstrip("/") + "/"
    repo = os.environ.get("GITHUB_REPOSITORY")
    if not repo or "/" not in repo:
        return None
    dueno, nombre = repo.split("/", 1)
    return f"https://{dueno.lower()}.github.io/{nombre}/"


def url_del_repo():
    repo = os.environ.get("GITHUB_REPOSITORY") or "Jdpachon9/mesa-ejecutiva"
    return f"https://github.com/{repo}#readme"


# ------------------------------------------------------------------ 1. Lo que se decidió desde la última sesión

def recoger_decisiones(memoria, bandido, gh, dueno, hoy, csv_texto, avisos):
    """Aplica las decisiones del issue y del CSV, premia a los temas y cierra los issues ya resueltos o vencidos."""
    cambios = []

    def aplicar(pid, decision, nota, por):
        p = memoria.decidir(pid, decision, nota, hoy, por)
        if p:
            if decision in ("aprobada", "descartada"):
                bandido.premiar(p["vp"], p["tema"], decision)
            cambios.append({"id": p["id"], "acta": p["sesion"], "titulo": p["titulo"], "vp_corto": p["vp_corto"],
                            "decision": decision, "nota": p.get("nota", "")})

    if gh:
        try:
            issues = gh.actas()
        except Exception as error:
            avisos.append(f"No se pudieron leer los issues ({type(error).__name__}); solo cuentan las decisiones del CSV.")
            issues = []
        for issue in issues:
            numero_issue = issue["number"]
            suyas = [p for p in memoria.propuestas if p.get("issue") == numero_issue]
            if not [p for p in suyas if p["estado"] == "pendiente"]:
                if issue.get("state") == "open" and suyas:
                    _cerrar(gh, numero_issue, suyas, avisos)
                continue
            marcas = decisiones.de_casillas(issue.get("body"))
            notas = {}
            if issue.get("comments"):
                try:
                    notas = decisiones.de_comentarios(gh.comentarios(numero_issue), dueno)
                except Exception as error:
                    avisos.append(f"No se pudieron leer los comentarios del issue {numero_issue} ({type(error).__name__}).")
            for p in suyas:
                decision_comentario, nota = notas.get(p["id"], (None, ""))
                decision = marcas.get(p["id"]) or decision_comentario
                if decision:
                    aplicar(p["id"], decision, nota, "issue")
                elif nota:
                    memoria.decidir(p["id"], None, nota, hoy, "issue")
            creado = datetime.fromisoformat(issue["created_at"].replace("Z", "+00:00")).date()
            if (hoy - creado).days >= config.DIAS_PARA_DECIDIR:
                for p in suyas:
                    if p["estado"] == "pendiente":
                        aplicar(p["id"], "sin_decision", "", "plazo")
            if all(p["estado"] != "pendiente" for p in suyas) and issue.get("state") == "open":
                _cerrar(gh, numero_issue, suyas, avisos)
    for pid, (decision, nota) in decisiones.de_csv(csv_texto).items():
        p = memoria.buscar(pid)
        if p and p["estado"] == "pendiente":
            aplicar(pid, decision, nota, "csv")
    return cambios


def _cerrar(gh, numero_issue, suyas, avisos):
    cuenta = {e: sum(p["estado"] == e for p in suyas) for e in ("aprobada", "descartada", "bloqueada", "sin_decision")}
    partes = [f"{n} {nombre}" for nombre, n in (("aprobadas", cuenta["aprobada"]), ("descartadas", cuenta["descartada"]),
                                                ("bloqueadas por Gobernanza", cuenta["bloqueada"]),
                                                ("sin decisión", cuenta["sin_decision"])) if n]
    try:
        gh.comentar(numero_issue, "La mesa leyó este issue y lo cierra: " + ", ".join(partes) + ".")
        gh.cerrar(numero_issue)
    except Exception as error:
        avisos.append(f"No se pudo cerrar el issue {numero_issue} ({type(error).__name__}).")


# ------------------------------------------------------------------ 2. Cada vicepresidencia propone

def sin_respaldo(producto):
    return (f"tu propuesta no se apoya en nada verificable: ninguna cita está tal cual en los artículos que leíste ni "
            f"en tus conversaciones con {producto.chat}, y no trae una cifra {de(producto.corto)} del expediente, de "
            "tus mediciones o de tu uso. Rehazla apoyándote en una cita real, en una conversación tuya o en una cifra "
            "real.")


def proponer(vp, tema, producto, expediente_vp, mediciones, fuentes, memoria, hoy, hoy_de_la_mesa, comparables,
             modelo, uso_propio="", fuentes_de_uso=()):
    """(propuesta o None, motivo). Hasta tres intentos: si falta algo, si no tiene respaldo o si la idea está
    repetida, se le pide rehacerla una vez; la última propuesta completa queda, con sus avisos."""
    sistema = instrucciones.sistema_vp(vp, producto)
    articulos = investigacion.como_texto(fuentes)
    correccion, pedido_respaldo, pedido_novedad, ultima = None, False, False, None
    for intento in range(3):
        contenido = instrucciones.contenido_vp(vp, tema, expediente_vp, mediciones, articulos, memoria, hoy,
                                               hoy_de_la_mesa, correccion, uso_propio, producto.repositorio)
        try:
            crudo = modelo.json(sistema, contenido)
        except JSONInvalido:
            correccion = "tu respuesta anterior no era JSON válido. Responde solo con el JSON pedido."
            continue
        except ErrorDelModelo as error:
            if ultima:
                break
            return None, str(error)
        try:
            p, avisos = validar(crudo, vp, list(fuentes) + list(fuentes_de_uso),
                                expediente_vp + "\n" + mediciones + "\n" + uso_propio)
        except Incompleta as error:
            correccion = f"tu respuesta anterior no sirvió porque {error}. Responde solo con el JSON pedido."
            continue
        p["texto_comparable"] = f"{p['titulo']} {p['problema']} {p['propuesta']}"
        parecida, valor = memoria.mas_parecida(p["texto_comparable"], hoy, config.DIAS_DE_MEMORIA, comparables,
                                               producto.repositorio)
        repetida = (parecida, valor) if parecida and valor >= config.UMBRAL_PARECIDO else None
        ultima = (p, avisos, repetida)
        if intento < 2 and not p["respaldo"] and not pedido_respaldo:
            pedido_respaldo, correccion = True, sin_respaldo(producto)
            continue
        if intento < 2 and repetida and not pedido_novedad:
            pedido_novedad = True
            correccion = (f"tu idea se parece mucho a «{parecida['titulo']}» ({parecida['id']}), que la mesa ya "
                          "propuso. Propón algo distinto sobre el mismo tema.")
            continue
        break
    if not ultima:
        return None, "no entregó una propuesta completa en tres intentos."
    p, avisos, repetida = ultima
    if repetida:
        p["parecida_a"] = {"id": repetida[0]["id"], "titulo": repetida[0]["titulo"], "similitud": repetida[1]}
        avisos.append(f"Se parece a {repetida[0]['id']} aunque se le pidió una idea distinta; no entra a las "
                      "decisiones de hoy.")
    if not p["respaldo"]:
        avisos.append("No trae ninguna cita ni cifra verificable; no entra a las decisiones de hoy.")
    p["avisos"] = avisos
    return p, None


# ------------------------------------------------------------------ 3. Las vicepresidencias usan el producto

def usar_producto(temas, carpeta_producto, modelo, memoria, clave, raiz, avisos, motor=None, llamador=None,
                  producto=None):
    """Cada vicepresidencia escribe sus conversaciones y se las hace al chat del producto. Devuelve
    ({vp: lo que vio}, resumen)."""
    n = config.CONSULTAS_POR_VP
    if n <= 0:
        return {}, None
    chat = producto.chat if producto else "el producto"
    if motor is None:
        try:
            motor = uso_producto.Motor(carpeta_producto)
        except Exception as error:  # si el chat cambió y no carga, la reunión sigue y el acta lo dice
            avisos.append(f"No se pudo cargar {chat} para usarlo hoy ({type(error).__name__}: {error}).")
            return {}, None
    anteriores = memoria.mesa.get("fallas_de_uso") or {}
    pedidos, repetidos = {}, {}
    for vp in VPS:
        repetir = anteriores.get(vp["id"]) or []
        try:
            pedidos[vp["id"]] = uso_producto.escribir_pedidos(vp, temas[vp["id"]], motor, modelo, n, repetir,
                                                              producto)
        except ErrorDelModelo as error:
            avisos.append(f"{vp['corto']} no pudo escribir sus conversaciones ({error}); solo repitió las de la sesión "
                          "anterior.")
            pedidos[vp["id"]] = [list(t) for t in repetir][:n]
        repetidos[vp["id"]] = min(len(repetir), n)
    if llamador is None:
        tope = None
        if config.LIMITE_DIARIO:
            tope = max(0, config.LIMITE_DIARIO - config.RESERVA_REUNION - modelo.uso["consultas"])
        llamador = uso_producto.Llamador(clave=os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY"),
                                         tope=tope)
    resultados = uso_producto.hacer_pedidos(pedidos, motor, llamador)
    hechos = sum(len(v) for v in resultados.values())
    planeados = sum(len(v) for v in pedidos.values())
    if hechos < planeados:
        avisos.append(f"Las vicepresidencias tuvieron {hechos} de {planeados} conversaciones con {chat}: "
                      f"{llamador.agotada or 'algunas no terminaron'}.")
    por_vp, numero_ejemplo = {}, 1
    fallas = {}
    for vp in VPS:
        lista = resultados.get(vp["id"]) or []
        seleccion = uso_producto.ejemplos(lista, config.EJEMPLOS_DE_USO)
        fuentes = uso_producto.fuentes_de_uso(seleccion, numero_ejemplo, f"Uso {de(chat)}")
        numero_ejemplo += len(fuentes)
        lecturas = uso_producto.resumir(lista, repetidos[vp["id"]])
        por_vp[vp["id"]] = {"pedidos": len(lista), "planeados": len(pedidos[vp["id"]]), "lecturas": lecturas,
                            "fuentes": fuentes, "texto": uso_producto.como_texto(lecturas, fuentes)}
        fallas[vp["id"]] = uso_producto.fallas_para_repetir(lista)
    memoria.mesa["fallas_de_uso"] = fallas
    archivo = uso_producto.guardar(raiz / "uso", clave, resultados)
    mensajes = sum(len(it["turnos"]) for lista in resultados.values() for it in lista)
    resumen = {"pedidos": hechos, "planeados": planeados, "por_vp": config.CONSULTAS_POR_VP, "unidad": "conversaciones",
               "mensajes": mensajes, "costo": costo(llamador.uso), "frenado": llamador.agotada,
               "archivo": f"uso/{archivo.name}"}
    return por_vp, resumen


# ------------------------------------------------------------------ 4. El resumen, escrito por el código

def resumen_ejecutivo(propuestas, para_hoy, vps, cambios, costo_sesion, uso_resumen=None, chat="el producto"):
    presentes = [v for v in vps if v["estado"] == "presente"]
    leidos = sum(len(v["leidos"]) for v in vps)
    evidencia = [e for p in propuestas for e in p["evidencia"] if e["verificada"]]
    citas = len(evidencia)
    de_uso = sum(e.get("tipo") == "uso" for e in evidencia)
    if not de_uso:
        donde = " en los artículos"
    elif de_uso == citas:
        donde = f" en sus conversaciones con {chat}"
    else:
        donde = f": {numero(citas - de_uso)} en artículos y {numero(de_uso)} en sus conversaciones con {chat}"
    partes = []
    if uso_resumen:
        partes.append(f"Antes de la reunión, las vicepresidencias tuvieron {numero(uso_resumen['pedidos'])} "
                      f"conversaciones con {chat}.")
    partes += [f"Se sentaron {len(presentes)} de 5 vicepresidencias, leyeron {leidos} "
              f"{'artículo' if leidos == 1 else 'artículos'} de los últimos 30 días y trajeron {len(propuestas)} "
              f"{'propuesta' if len(propuestas) == 1 else 'propuestas'}, con {citas} "
              f"{'cita comprobada' if citas == 1 else 'citas comprobadas'}{donde if citas else ''}."]
    if para_hoy:
        p = next(p for p in propuestas if p["id"] == para_hoy[0])
        partes.append(f"La de mayor puntaje es «{p['titulo']}», de {p['vp_corto']} (ICE {p['ice']['total']}).")
    condiciones = sum(p["revision"]["veredicto"] == "con condiciones" for p in propuestas)
    bloqueadas = sum(p["estado"] == "bloqueada" for p in propuestas)
    if condiciones or bloqueadas:
        trozos = []
        if condiciones:
            trozos.append(f"puso condiciones a {condiciones}")
        if bloqueadas:
            trozos.append(f"bloqueó {bloqueadas}")
        partes.append("Gobernanza " + " y ".join(trozos) + ".")
    aprobadas = sum(c["decision"] == "aprobada" for c in cambios)
    descartadas = sum(c["decision"] == "descartada" for c in cambios)
    vencidas = sum(c["decision"] == "sin_decision" for c in cambios)
    if aprobadas or descartadas:
        partes.append(f"Desde la sesión anterior se {'aprobó' if aprobadas == 1 else 'aprobaron'} {aprobadas} y se "
                      f"{'descartó' if descartadas == 1 else 'descartaron'} {descartadas}.")
    if vencidas:
        partes.append(f"{vencidas} {'propuesta se cerró' if vencidas == 1 else 'propuestas se cerraron'} sin "
                      "decisión al cumplir el plazo.")
    total = costo_sesion["usd"] + ((uso_resumen or {}).get("costo") or {}).get("usd", 0)
    partes.append(f"Todo costaría {dolares(total)} a precio de lista.")
    return " ".join(partes)


# ------------------------------------------------------------------ La sesión completa

def sesionar(raiz=config.RAIZ, modelo=None, gh=None, ahora=None, uso_real=None, investigar=investigacion.investigar,
             info=None, forzar=False, salida=print, motor=None, llamador=None):
    """Una sesión de la mesa. 'uso_real', 'investigar' e 'info' se pueden pasar ya listos (así las prueba el código);
    si no, se leen de verdad: la hoja de uso, GDELT y los artículos, y GitHub."""
    ahora = ahora or datetime.now(ZoneInfo(config.ZONA))
    ahora_utc = ahora.astimezone(timezone.utc)
    hoy = ahora.date()
    carpeta_actas, carpeta_estado = raiz / "actas", raiz / "estado"
    carpeta_actas.mkdir(parents=True, exist_ok=True)
    producto = leer_producto(raiz / config.FICHA_PRODUCTO)
    memoria = Memoria(carpeta_estado)
    repo = url_del_repo()

    clave = hoy.isoformat()
    if (carpeta_actas / f"{clave}.json").exists():
        if not forzar:
            salida(f"Ya hay acta de hoy ({clave}). Para otra sesión el mismo día, corre con MESA_FORZAR=true.")
            actas.construir_sitio(raiz, producto, {p["id"]: p for p in memoria.propuestas}, repo)
            return None
        n = 2
        while (carpeta_actas / f"{clave}-{n}.json").exists():
            n += 1
        clave = f"{clave}-{n}"

    carpeta_producto = raiz / config.CARPETA_PRODUCTO
    expedientes, procedencia_repo = expediente.leer(carpeta_producto, producto.repositorio, producto.corto)

    bandido = Bandido(memoria.bandido)
    avisos = []
    if memoria.mesa.get("sesiones") and \
            (memoria.mesa.get("producto") or "Jdpachon9/pricex-2").lower() != producto.repositorio.lower():
        # Cambió el producto que asesora la mesa: lo que falló con el anterior ya no se repite
        avisos.append(f"Desde esta sesión la mesa asesora {producto.corto} ({producto.repositorio}).")
        memoria.mesa["fallas_de_uso"], memoria.mesa["ultimo_tema"] = {}, {}
    memoria.mesa["producto"] = producto.repositorio
    archivo_csv = carpeta_estado / "decisiones.csv"
    csv_texto = archivo_csv.read_text(encoding="utf-8") if archivo_csv.exists() else ""
    dueno = os.environ.get("GITHUB_REPOSITORY_OWNER") or (os.environ.get("GITHUB_REPOSITORY") or "").split("/")[0]
    cambios = recoger_decisiones(memoria, bandido, gh, dueno, hoy, csv_texto, avisos)

    datos_hoja, procedencia_hoja, nota_hoja = uso_real if uso_real is not None else uso.tomar()
    if nota_hoja:
        avisos.append(nota_hoja)
    repo_info = info if info is not None else info_repo(producto.repositorio, os.environ.get("GITHUB_TOKEN"))
    mediciones = instrumentos.medir(datos_hoja, ahora_utc, carpeta_producto, repo_info)
    comun = instrumentos.como_texto(mediciones["comun"])
    leidas_antes = memoria.mesa.setdefault("fuentes_usadas", {})

    temas, muestras_de = {}, {}
    for vp in VPS:
        tema_id, muestras = bandido.elegir(vp["id"], [t["id"] for t in vp["temas"]], clave,
                                           memoria.mesa["ultimo_tema"].get(vp["id"]))
        temas[vp["id"]] = next(t for t in vp["temas"] if t["id"] == tema_id)
        muestras_de[vp["id"]] = muestras

    uso_por_vp, uso_resumen = usar_producto(temas, carpeta_producto, modelo, memoria, clave, raiz, avisos, motor,
                                            llamador, producto)
    if uso_resumen:
        salida(f"Las vicepresidencias tuvieron {uso_resumen['pedidos']} conversaciones con {producto.chat}.")

    propuestas, registro, hoy_de_la_mesa, comparables = [], [], [], []
    for vp in VPS:
        tema, muestras = temas[vp["id"]], muestras_de[vp["id"]]
        tema_id = tema["id"]
        propio = uso_por_vp.get(vp["id"]) or {}
        fuentes, investigado, avisos_inv = investigar(tema, ahora=ahora_utc, usados=set(leidas_antes))
        avisos.extend(f"{vp['corto']}: {a}" for a in avisos_inv)
        medicion_texto = comun + "\n" + instrumentos.como_texto(mediciones[vp["id"]])
        p, motivo = proponer(vp, tema, producto, expedientes[vp["id"]], medicion_texto, fuentes, memoria, hoy,
                             hoy_de_la_mesa, comparables, modelo, propio.get("texto", ""), propio.get("fuentes", []))
        leidos = [{k: f[k] for k in ("id", "titulo", "medio", "fecha", "enlace", "idioma", "palabras")}
                  for f in fuentes if f.get("texto")]
        fila = {"vp": vp["id"], "tema": tema_id, "tema_nombre": tema["nombre"], "muestras": muestras,
                "investigacion": investigado, "leidos": leidos,
                "titulares": [{k: f[k] for k in ("id", "titulo", "medio", "fecha", "enlace")}
                              for f in fuentes if not f.get("texto")],
                "estado": "presente" if p else "ausente", "motivo": motivo or ""}
        for f in leidos:
            leidas_antes[f["enlace"]] = hoy.isoformat()
        if p:
            p.update(id=memoria.siguiente_id(len(propuestas)), vp=vp["id"], vp_nombre=vp["nombre"],
                     vp_corto=vp["corto"], tema=tema_id, tema_nombre=tema["nombre"])
            todas = list(fuentes) + list(propio.get("fuentes", []))
            for e in p["evidencia"]:
                fuente = next(f for f in todas if f["id"] == e["fuente"])
                e.update(titulo=fuente["titulo"], medio=fuente["medio"], fecha=fuente["fecha"], enlace=fuente["enlace"])
            propuestas.append(p)
            hoy_de_la_mesa.append(f"{p['titulo']} ({vp['corto']})")
            comparables.append({"id": p["id"], "titulo": p["titulo"], "texto_comparable": p["texto_comparable"]})
            fila["propuesta"] = p["id"]
        registro.append(fila)
        salida(f"{vp['corto']}: tema «{tema['nombre']}», {len(leidos)} artículos leídos, "
               + (f"propuesta {p['id']}." if p else f"sin propuesta ({motivo})."))

    if not propuestas:
        raise ErrorDelModelo("ninguna vicepresidencia pudo proponer: "
                             + "; ".join(sorted({f["motivo"] for f in registro})))

    revisora = POR_ID[REVISORA]
    a_revisar = [p for p in propuestas if p["vp"] != REVISORA]
    revisiones = {}
    if a_revisar:
        try:
            crudo = modelo.json(instrucciones.sistema_revision(revisora, producto),
                                instrucciones.contenido_revision(a_revisar))
            revisiones = validar_revision(crudo, {p["id"] for p in a_revisar})
        except ErrorDelModelo as error:
            avisos.append(f"Gobernanza no pudo revisar en esta sesión ({error}).")
    for p in propuestas:
        if p["vp"] == REVISORA:
            p["revision"] = {"veredicto": "propia", "riesgo": "", "condicion": ""}
        else:
            p["revision"] = revisiones.get(p["id"]) or {"veredicto": "sin revisión", "riesgo": "", "condicion": ""}
        p["ice"] = calcular(p, revisada_por_otra=p["vp"] != REVISORA, corto=producto.corto, chat=producto.chat)
        p["estado"] = "bloqueada" if p["revision"]["veredicto"] == "bloquear" else "pendiente"

    orden = {vp["id"]: i for i, vp in enumerate(VPS)}
    decidibles = sorted((p for p in propuestas if p["estado"] == "pendiente" and p["respaldo"]
                         and not p.get("parecida_a")), key=lambda p: (-p["ice"]["total"], orden[p["vp"]]))
    para_hoy = [p["id"] for p in decidibles[:config.PARA_DECIDIR_HOY]]
    for p in propuestas:
        if p["estado"] == "bloqueada":
            bandido.premiar(p["vp"], p["tema"], "bloqueada")

    limite = (hoy - timedelta(days=config.DIAS_DE_NOTICIAS)).isoformat()
    memoria.mesa["fuentes_usadas"] = {u: f for u, f in leidas_antes.items() if f >= limite}

    costo_sesion = costo(modelo.uso)
    acta = {
        "version": 3, "numero": memoria.mesa["sesiones"] + 1, "clave": clave, "fecha": hoy.isoformat(),
        "hora": hora(ahora), "modelo": getattr(modelo, "modelo", config.MODELO),
        "producto": producto.como_acta(),
        "resumen": resumen_ejecutivo(propuestas, para_hoy, registro, cambios, costo_sesion, uso_resumen,
                                     producto.chat),
        "decisiones_previas": cambios, "mediciones": mediciones,
        "lecturas": {"repositorio": procedencia_repo, "hoja": procedencia_hoja, "github": repo_info},
        "vps": registro, "propuestas": propuestas, "para_hoy": para_hoy, "costo": costo_sesion,
        "uso": {"resumen": uso_resumen, "por_vp": {k: {c: v[c] for c in ("pedidos", "planeados", "lecturas", "fuentes")}
                                                    for k, v in uso_por_vp.items()}},
        "avisos": avisos, "issue": None,
        "aprendizaje": {vp["id"]: bandido.resumen(vp["id"], [t["id"] for t in vp["temas"]], clave) for vp in VPS},
    }

    sitio_url = url_del_sitio()
    url_acta = f"{sitio_url}actas/{clave}.html" if sitio_url else None
    if gh:
        try:
            gh.asegurar_etiqueta()
            acta["issue"] = gh.abrir(f"Acta n.º {acta['numero']}: propuestas del {fecha_larga(hoy)}",
                                     actas.cuerpo_issue(acta, url_acta))
        except Exception as error:
            avisos.append(f"No se pudo abrir el issue ({type(error).__name__}); decide en estado/decisiones.csv.")

    for p in propuestas:
        memoria.propuestas.append({
            "id": p["id"], "sesion": clave, "fecha": hoy.isoformat(), "producto": producto.repositorio,
            "vp": p["vp"], "vp_corto": p["vp_corto"], "tema": p["tema"], "titulo": p["titulo"],
            "resumen": p["propuesta"], "dinero": p.get("dinero", ""),
            "texto_comparable": p["texto_comparable"], "ice": p["ice"]["total"], "estado": p["estado"], "nota": "",
            "issue": (acta["issue"] or {}).get("numero")})
    memoria.mesa["sesiones"] = acta["numero"]
    memoria.mesa["ultima_sesion"] = clave
    memoria.mesa["ultimo_tema"] = {v["vp"]: v["tema"] for v in registro}
    memoria.bandido = bandido.estado

    (carpeta_actas / f"{clave}.json").write_text(json.dumps(acta, ensure_ascii=False, indent=1) + "\n",
                                                 encoding="utf-8")
    texto_md = actas.markdown(acta)
    (carpeta_actas / f"{clave}.md").write_text(texto_md, encoding="utf-8")
    memoria.guardar()
    actas.construir_sitio(raiz, producto, {p["id"]: p for p in memoria.propuestas}, repo)

    resumen_pasos = os.environ.get("GITHUB_STEP_SUMMARY")
    if resumen_pasos:
        with open(resumen_pasos, "a", encoding="utf-8") as f:
            f.write(texto_md + "\n")
    for aviso in avisos:
        salida(f"Aviso: {aviso}")
    salida(f"Acta n.º {acta['numero']} lista: {len(propuestas)} propuestas, para decidir hoy: "
           f"{', '.join(para_hoy) or 'ninguna'}. Costo a precio de lista: {dolares(costo_sesion['usd'])} "
           f"({numero(costo_sesion['consultas'])} consultas).")
    return acta


def main():
    clave = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if not clave:
        print("Falta el secreto GEMINI_API_KEY. Agrégalo en Settings > Secrets and variables > Actions. "
              "La mesa no inventa actas sin el modelo.", file=sys.stderr)
        return 2
    forzar = (os.environ.get("MESA_FORZAR") or "").strip().lower() == "true"
    try:
        sesionar(modelo=Gemini(clave), gh=GitHub.desde_entorno(), forzar=forzar)
    except (ErrorDelModelo, expediente.SinProducto) as error:
        print(f"La sesión no se pudo hacer: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
