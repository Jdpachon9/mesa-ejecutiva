"""Pruebas del código, sin internet ni Gemini.

Para comprobar las reglas sin gastar consultas, estas pruebas usan respuestas y textos de ejemplo escritos a mano, que
viven solo en este archivo: nunca se publican, nunca alimentan un acta y no cuentan como resultado. Las actas reales
salen únicamente de la sesión diaria, con Gemini, los artículos que lee la mesa y los datos reales del producto.

Correr desde la raíz del repositorio: python -m unittest discover -s pruebas -v
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import urllib.error
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from mesa import acta as actas  # noqa: E402
from mesa import config, decisiones, expediente, instrumentos, investigacion, reunion, texto, uso, uso_producto  # noqa: E402

# Las pruebas nunca tocan GitHub ni escriben en el resumen de la corrida. En GitHub Actions estas variables ya vienen
# puestas (el dueño real, el archivo del resumen), así que se borran para que las sesiones de ejemplo no se mezclen
# con la sesión real ni la cambien.
for _variable in ("GITHUB_REPOSITORY", "GITHUB_REPOSITORY_OWNER", "GITHUB_STEP_SUMMARY", "GITHUB_TOKEN", "GITHUB_API_URL",
                  "HOJA_PILOTO_URL", "HOJA_PILOTO_CUENTA"):
    os.environ.pop(_variable, None)
from mesa.bandido import Bandido  # noqa: E402
from mesa.memoria import Memoria  # noqa: E402
from mesa.propuesta import Incompleta, validar, validar_revision, verificar_cita  # noqa: E402
from mesa.puntaje import calcular  # noqa: E402
from mesa.vps import POR_ID, VPS  # noqa: E402

BOGOTA = ZoneInfo("America/Bogota")

# ------------------------------------------------------------------ Ejemplos escritos a mano (solo para las pruebas)

README_DE_EJEMPLO = """# Proyecto de ejemplo para las pruebas

**Un eslogan de ejemplo.**

Texto de ejemplo del proyecto. Costo por respuesta: US$ 0,0012 (unos $4).

## El problema, en cifras
Ejemplo del problema: 75 % de ejemplo.

## Cómo funciona
Ejemplo de cómo funciona.

## Qué está construido
Ejemplo de lo que está construido.

## Cómo se mide la tracción
Ejemplo de cómo se mide.

## Por qué ahora
Ejemplo de por qué ahora.

## Modelo de negocio y ruta regulatoria
El proyecto no recibe depósitos ni presta plata propia. Con 5 toneladas, una comisión de 0,5 % deja unos 10.000 millones.

## Qué buscamos
Ejemplo de lo que se busca.
"""

# Archivos del chat que la mesa lee como texto (con ast), sin ejecutarlos
CODIGO_DE_EJEMPLO = {
    "bot/reparto.py": 'PRECIO_GRAMO = 400_000\nTASAS = {"titular": {"regalias": 4, "fondo": 3, "cuota": 12},\n'
                      '         "barequero": {"regalias": 4, "fondo": 0, "cuota": 10}}\nTOPE_MES_BAREQUERO = 35\n'
                      'TOPE_ANIO_BAREQUERO = 420\nSUBCUENTA = 0.75\n',
    "bot/textos.py": 'FAQ_LISTA = [("faq_costo", "¿Cuánto cuesta?", "x"), ("faq_banco", "¿Es un banco?", "x")]\n'
                     'FAQ = {"faq_costo": ("Para el minero, registrarse no cuesta. Pagan el comprador y la "\n'
                     '                     "entidad financiera."), "faq_banco": "No. No recibimos depósitos."}\n'
                     'FICHA = """' + "Ficha de ejemplo. " * 40 + '"""\n',
    "bot/flujo.py": "MAX_POR_PERSONA = 60\nMAX_IA_AL_DIA = 300\n",
    "bot/ia.py": 'MODELO = "gemini-de-ejemplo"\n',
    "bot/hoja.py": 'COLUMNAS = {"inscritos": ["fecha", "telefono", "nombre", "perfil", "municipio", "pago", "gramos_mes", '
                   '"negado", "credito_para", "asociados", "compra_mes", "origen_util", "atiende_mineros", '
                   '"autorizacion", "canal"]}\nPERFILES_MINEROS = {"Minero con título", "Minero en formalización", '
                   '"Barequero o subsistencia", "Asociación o cooperativa"}\n',
    "docs/privacidad.html": "<html><body>Política de datos de ejemplo.</body></html>\n",
    "pruebas/test_chat.py": "def test_uno():\n    pass\n\n\ndef test_dos():\n    pass\n\n\ndef test_tres():\n    pass\n",
}


def texto_de_ejemplo(n, tema):
    frases = [f"Esta es la frase número {i} del artículo de ejemplo {n} sobre {tema}, escrita solo para las pruebas"
              for i in range(1, 9)]
    return "\n".join(f"{f}. Sigue con más palabras de relleno para llegar a un párrafo largo." for f in frases)


def investigar_de_ejemplo(tema, ahora=None, usados=()):
    fuentes = [{"id": f"F{i}", "titulo": f"Artículo de ejemplo {i} sobre {tema['nombre']}", "medio": "ejemplo.org",
                "fecha": (ahora - timedelta(days=i)).date().isoformat(), "enlace": f"https://ejemplo.org/{tema['id']}/{i}",
                "idioma": "es", "pais": "Colombia", "texto": texto_de_ejemplo(i, tema["nombre"]), "palabras": 300}
               for i in (1, 2)]
    fuentes.append({"id": "F3", "titulo": "Titular sin artículo", "medio": "ejemplo.net", "fecha": "",
                    "enlace": "https://ejemplo.net/t", "idioma": "es", "pais": "", "texto": None})
    return fuentes, {"candidatos": 5, "intentos": 4, "leidos": 2, "no_leidos": {}}, []


def hoja_de_ejemplo():
    """Una hoja de inscritos escrita a mano, con la forma de la del chat: 6 mineros, 5 compradores y 1 entidad."""
    base = datetime(2026, 11, 30, 9, 0)
    filas = []
    mineros = [("Minero con título", "Efectivo", "De 35 a 100 g", "Sí"),
               ("Minero con título", "Los dos", "De 100 a 500 g", "No"),
               ("Barequero o subsistencia", "Efectivo", "De 20 a 35 g", "Sí"),
               ("Barequero o subsistencia", "Transferencia", "Menos de 10 g", "No he pedido"),
               ("Asociación o cooperativa", "Efectivo", "De 500 g a 2 kg", "Sí"),
               ("Minero en formalización", "Efectivo", "Prefiero no decir", "Sí")]
    for i, (perfil, pago, gramos, negado) in enumerate(mineros):
        filas.append({"fecha": (base - timedelta(days=3 * i)).strftime("%Y-%m-%d %H:%M"), "telefono": f"5730000000{i}",
                      "nombre": f"Persona de ejemplo {i}", "perfil": perfil, "municipio": "Municipio de ejemplo",
                      "pago": pago, "gramos_mes": gramos, "negado": negado, "credito_para": "Equipos y maquinaria",
                      "asociados": "40" if perfil.startswith("Asociación") else "", "autorizacion": "2026-11-30 09:00",
                      "canal": "WhatsApp"})
    for i, (compra, util) in enumerate([("De 2 a 10 kg", "Sí, me sirve"), ("De 500 g a 2 kg", "Sí, me sirve"),
                                        ("Menos de 500 g", "Depende del costo"), ("Más de 10 kg", "Sí, me sirve"),
                                        ("De 2 a 10 kg", "No lo necesito")]):
        filas.append({"fecha": (base - timedelta(days=i)).strftime("%Y-%m-%d %H:%M"), "telefono": f"5731000000{i}",
                      "nombre": f"Compradora de ejemplo {i}", "perfil": "Comprador de oro", "municipio": "Ciudad",
                      "compra_mes": compra, "origen_util": util, "autorizacion": "2026-11-30 09:00", "canal": "WhatsApp"})
    filas.append({"fecha": "2026-11-29 10:00", "telefono": "573200000000", "nombre": "Entidad de ejemplo",
                  "perfil": "Entidad financiera", "atiende_mineros": "Solo algunos", "autorizacion": "",
                  "canal": "WhatsApp"})
    encabezado = sorted({c for f in filas for c in f})
    crudo = {"inscritos": (encabezado, filas),
             "mensajes": (["fecha", "telefono", "nombre", "mensaje"], [{"fecha": "2026-11-29 11:00", "mensaje": "x"},
                                                                       {"fecha": "2026-11-20 11:00", "mensaje": "y"}]),
             "solicitudes": (["fecha", "telefono", "tipo", "estado"], [{"fecha": "2026-11-28 08:00", "tipo": "borrar",
                                                                        "estado": "pendiente"}])}
    datos = uso.preparar(crudo)
    return datos, {"inscritos": 12, "mensajes": 2, "solicitudes": 1}, None


class ModeloDeEjemplo:
    """Responde con la forma de Gemini y propuestas fijas por vicepresidencia. Solo existe en las pruebas."""

    IDEAS = {
        "monetizacion": ("Cobrar al comprador una tarifa por lote trazado", "tarifa lote comprador cobro",
                         "Ofrecer a tres compradores el lote con el origen verificado por una tarifa fija y medir cuántos pagan."),
        "producto": ("Entregar el expediente de crédito en un PDF de una página", "expediente banco documento hoja",
                     "Armar el expediente en una página que la cooperativa pueda leer en dos minutos."),
        "tecnologia": ("Acortar la ficha que lee la IA en cada respuesta", "ficha tokens costo respuesta",
                       "Dejar en la ficha solo lo que se pregunta y medir el costo por respuesta antes y después."),
        "gobernanza": ("Publicar cómo se calculan los topes de subsistencia", "topes transparencia regla publicación",
                       "Explicar en la página la regla de los 35 g y los 420 g con su fuente."),
        "marketing": ("Llevar el video a los compradores del congreso", "video compradores congreso contacto",
                      "Mandar el video y una propuesta de precio a los cinco compradores que se conocieron en Ibagué."),
    }
    OTRAS = {
        "monetizacion": ("Cobrar a la cooperativa por cliente verificado", "cooperativa cliente pago verificado",
                         "Proponer a una cooperativa un pago por cada minero que le llegue con el expediente listo."),
        "producto": ("Avisar al minero cuando su expediente esté listo", "aviso expediente listo mensaje",
                     "Mandarle un mensaje al minero cuando complete tres meses de ventas trazadas."),
        "tecnologia": ("Responder sin IA las preguntas de costos", "preguntas costos respuesta guardada",
                       "Guardar respuestas fijas para las cinco preguntas de plata más comunes."),
        "gobernanza": ("Revisar cada mes las solicitudes de borrado", "borrado revisión plazo solicitudes",
                       "Fijar un día al mes para atender los pedidos de borrar datos."),
        "marketing": ("Alianza con la asociación de profesionales mineros", "alianza gremio asociación evento",
                      "Pedir un espacio en la próxima reunión del gremio para mostrar el piloto."),
    }

    def __init__(self, dia=1, repetir=None, incompleta=None, sin_respaldo_una_vez=(), sin_respaldo_siempre=(),
                 titulo_raro=None):
        self.modelo = "modelo-de-ejemplo"
        self.uso = {"consultas": 0, "tokens_entrada": 0, "tokens_salida": 0, "segundos": 0.0, "busquedas": 0}
        self.dia, self.repetir, self.incompleta, self.titulo_raro = dia, repetir, incompleta, titulo_raro
        self.una_vez, self.siempre = set(sin_respaldo_una_vez), set(sin_respaldo_siempre)
        self.pedidos, self.vistas = [], {}

    def json(self, sistema, contenido):
        self.pedidos.append((sistema, contenido))
        self.uso["consultas"] += 1
        self.uso["tokens_entrada"] += len(sistema + contenido) // 4
        self.uso["tokens_salida"] += 400
        if "revisas" in sistema:
            ids = re.findall(r"^## (P-\d{4}) \(([^)]+)\)", contenido, re.M)
            veredictos = {"VP de Monetización": ("con condiciones", "", "Cobrar con un aliado vigilado"),
                          "VP de Marketing y Comercial": ("bloquear", "Pide listar a los inscritos por municipio", "")}
            return [{"id": pid, "veredicto": veredictos.get(nombre, ("sin reparos", "", ""))[0],
                     "riesgo": veredictos.get(nombre, ("", "", ""))[1],
                     "condicion": veredictos.get(nombre, ("", "", ""))[2]} for pid, nombre in ids]
        vp = next(v for v in VPS if f"Eres la {v['nombre']} " in sistema)
        escribir = re.search(r"Escribe (\d+) conversaciones distintas", sistema)
        if escribir:
            n = int(escribir.group(1))
            return {"conversaciones": [f"mensaje {k} de {vp['corto']} dia {self.dia}" + (" nevera" if k % 3 == 0 else "")
                                       for k in range(n)] + [["primer mensaje de ejemplo", "¿y cuánto cobran?"]]}
        self.vistas[vp["id"]] = self.vistas.get(vp["id"], 0) + 1
        if vp["id"] == self.incompleta and self.vistas[vp["id"]] == 1:
            return {"titulo": "Algo a medias"}
        repetida = vp["id"] == self.repetir and "se parece mucho" not in contenido
        ideas = self.IDEAS if (self.dia == 1 or repetida) else self.OTRAS
        titulo, palabras_, propuesta = ideas[vp["id"]]
        if self.dia > 2 and not repetida:
            titulo, palabras_, propuesta = (f"{titulo} (versión {self.dia})", f"{palabras_} ronda{self.dia}",
                                            f"{propuesta} Ronda {self.dia} con vecinos{self.dia} y barrio{self.dia}.")
        if self.titulo_raro and vp["id"] == "producto":
            titulo = self.titulo_raro
        sin_respaldo = vp["id"] in self.siempre or (vp["id"] in self.una_vez and "nada verificable" not in contenido)
        leidos = re.findall(r"^\[(F\d+)\][^\n]*\n<<<\n(.*?)\n>>>", contenido, re.M | re.S)
        medida = re.search(r"^- Inscritos al piloto: ([^\n]+)", contenido, re.M)
        if sin_respaldo or not leidos:
            evidencia, dato = [{"fuente": "F1", "cita": "una frase que ningún artículo de ejemplo dijo nunca"}], ""
        else:
            fid, texto_ = leidos[0]
            evidencia = [{"fuente": fid, "cita": "«" + texto_.split(". ")[0] + "»"}, {"fuente": "F3", "cita": "x " * 8}]
            caso = re.search(r"^\[(U-\d{3})\] \([^)]*\) Escribió: «[^»]*» → Chat: «([^»]*)»", contenido, re.M)
            if caso and vp["id"] != "gobernanza":
                evidencia.append({"fuente": caso.group(1), "cita": caso.group(2)})
            dato = ("Costo por respuesta: US$ 0,0012 (unos $4)" if vp["id"] == "tecnologia" else
                    "El 80 % de los compradores paga" if vp["id"] == "marketing" else
                    medida.group(1) if medida and vp["id"] == "producto" else "")
        return {
            "titulo": titulo,
            "tendencia": "Los artículos muestran un cambio en el tema [F1]. Más detalle en https://ejemplo.com/nota",
            "evidencia": evidencia + [{"fuente": "F99", "cita": "fuente inventada por el modelo de ejemplo"}],
            "problema": f"Hoy falta {palabras_}.",
            "propuesta": propuesta,
            "dinero": f"Supuesto: tres compradores pagarían $50.000 por lote ({vp['corto']}).",
            "metrica": vp["metricas"][0] if vp["id"] != "marketing" else "Seguidores en redes",
            "impacto": 4, "esfuerzo": "S" if vp["id"] == "producto" else "M",
            "experimento": {"prueba": "Dos semanas con los contactos del congreso.",
                            "criterio_exito": "Que paguen 3 de 10" if vp["id"] != "gobernanza" else "",
                            "dias": 14},
            "riesgos": ["Que nadie quiera pagar"],
            "dato_interno": dato,
        }


class MotorDeEjemplo:
    """Hace las veces del chat en las pruebas: responde con eventos de ejemplo y gasta una consulta por mensaje."""
    menu = ["Inscribirme al piloto", "Simular una venta"]
    perfiles = ["Minero con título", "Comprador de oro"]
    preguntas = ["¿Cuánto cuesta?"]

    def atender(self, turnos, llamar, sesion):
        salida = []
        for i, texto_ in enumerate(turnos):
            llamar("instrucciones", texto_)
            falla = "nevera" in texto_
            evento = {"turno": i + 1, "ia": not falla, "ia_descartada": False, "no_se": falla, "otra_vez": False,
                      "faq": "", "simulacion": False, "inscripcion": "", "equipo": False, "borrado": False,
                      "limite": False, "pregunta_precio": bool(uso_producto.PRECIOS.search(texto.normalizar(texto_))),
                      "consultas": 1, "segundos_modelo": 1.5, "tokens_entrada": 2400, "tokens_salida": 120,
                      "costo_usd": 0.0012}
            salida.append({"pedido": texto_, "respuesta": f"Respuesta de ejemplo número uno para {texto_}",
                           "evento": evento})
        return salida


def llamador_de_ejemplo(tope=None):
    llamador = uso_producto.Llamador(por_minuto=100000, tope=tope, consultar=lambda i, m: {
        "texto": "{}", "segundos": 0.01, "tokens_entrada": 100, "tokens_salida": 20})
    llamador.dormir = lambda segundos: None
    return llamador


class GitHubDeEjemplo:
    def __init__(self):
        self.issues, self.comentados, self.cerrados = [], [], []

    def asegurar_etiqueta(self):
        pass

    def actas(self, cuantas=30):
        return list(reversed(self.issues))

    def comentarios(self, numero):
        return next(i for i in self.issues if i["number"] == numero)["_comentarios"]

    def abrir(self, titulo, cuerpo):
        numero = len(self.issues) + 1
        self.issues.append({"number": numero, "title": titulo, "body": cuerpo, "state": "open",
                            "created_at": self._creado, "comments": 0, "_comentarios": [],
                            "user": {"login": "github-actions[bot]"}})
        return {"numero": numero, "url": f"https://github.com/dueno/mesa/issues/{numero}"}

    def comentar(self, numero, texto_):
        self.comentados.append((numero, texto_))

    def cerrar(self, numero):
        self.cerrados.append(numero)
        next(i for i in self.issues if i["number"] == numero)["state"] = "closed"


def repo_de_prueba():
    carpeta = Path(tempfile.mkdtemp(prefix="mesa_"))
    shutil.copytree(RAIZ / "producto", carpeta / "producto")
    shutil.copytree(RAIZ / "marca", carpeta / "marca")
    producto = carpeta / "asesorado"
    producto.mkdir()
    (producto / "README.md").write_text(README_DE_EJEMPLO, encoding="utf-8")
    for ruta, contenido in CODIGO_DE_EJEMPLO.items():
        (producto / ruta).parent.mkdir(parents=True, exist_ok=True)
        (producto / ruta).write_text(contenido, encoding="utf-8")
    return carpeta


def sesion(carpeta, dia, modelo, gh, uso_real=None):
    ahora = datetime(2026, 12, 1, 6, 20, tzinfo=BOGOTA) + timedelta(days=dia - 1)
    gh._creado = ahora.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return reunion.sesionar(raiz=carpeta, modelo=modelo, gh=gh, ahora=ahora,
                            uso_real=uso_real or hoja_de_ejemplo(), investigar=investigar_de_ejemplo,
                            info={"estrellas": 3, "forks": 1, "seguidores": 2, "issues_abiertos": 0},
                            salida=lambda *_: None, motor=MotorDeEjemplo(), llamador=llamador_de_ejemplo())


def marcar(cuerpo, pid, casilla):
    """Marca la casilla de una propuesta, como cuando se toca en el celular."""
    lineas, dentro = cuerpo.split("\n"), False
    for i, linea in enumerate(lineas):
        if linea.startswith("### "):
            dentro = linea.startswith(f"### {pid}:")
        elif dentro and linea == f"- [ ] {casilla}":
            lineas[i] = f"- [x] {casilla}"
    return "\n".join(lineas)


# ------------------------------------------------------------------ Pruebas por pieza

class PruebaTexto(unittest.TestCase):
    def test_cifras_normalizadas(self):
        self.assertEqual(texto.cifras("US$ 0,0012 (unos $4) y $1.000.000"), {0.0012, 4.0, 1000000.0})
        self.assertEqual(texto.cifras("59 de 59, 4,0 segundos, 61 %"), {59.0, 4.0, 61.0})

    def test_parecido(self):
        a = "Alertas de bajada de precio por correo"
        self.assertGreater(texto.parecido(a, "Alerta de bajada del precio por correo electrónico"), 0.6)
        self.assertLess(texto.parecido(a, "Página de transparencia sobre la IA"), 0.1)

    def test_sin_enlaces_y_comparable(self):
        self.assertEqual(texto.sin_enlaces("Mira https://x.co/a y www.y.com ya"), "Mira y ya")
        self.assertEqual(texto.comparable("«El 70 %, dijo», “usa” Alertas."), "el 70 dijo usa alertas")


class PruebaBandido(unittest.TestCase):
    def test_aprende_y_explora(self):
        b = Bandido()
        for _ in range(8):
            b.premiar("producto", "comparar", "aprobada")
        b.premiar("producto", "movil", "descartada")
        ganadores = [b.elegir("producto", ["comparar", "movil", "voz_foto"], f"dia-{i}")[0] for i in range(300)]
        self.assertGreater(ganadores.count("comparar"), 200)     # insiste en lo que apruebas
        self.assertGreater(ganadores.count("voz_foto"), 5)        # pero sigue probando lo poco explorado
        self.assertLess(ganadores.count("movil"), ganadores.count("voz_foto"))

    def test_misma_semilla_mismo_tema_y_no_repite(self):
        b = Bandido()
        temas = ["a", "b", "c"]
        self.assertEqual(b.elegir("vp", temas, "2026-12-01"), b.elegir("vp", temas, "2026-12-01"))
        self.assertNotEqual(b.elegir("vp", temas, "x", evitar="a")[0], "a")

    def test_bloqueada_resta_medio_punto(self):
        b = Bandido()
        b.premiar("marketing", "canales", "bloqueada")
        self.assertEqual(b.cuentas("marketing", "canales"), (1.0, 1.5))


class PruebaDecisiones(unittest.TestCase):
    CUERPO = """## Para decidir hoy

### P-0001: Algo
> VP de Producto. Tema: X.
> - [x] Aprobar
- [x] Aprobar
- [ ] Descartar

### P-0002: Otra
- [x] Aprobar
- [x] Descartar

### P-0003: Tercera
- [ ] Aprobar
- [X] Descartar

## Bloqueadas
- [x] Aprobar
"""

    def test_casillas(self):
        self.assertEqual(decisiones.de_casillas(self.CUERPO), {"P-0001": "aprobada", "P-0003": "descartada"})

    def test_texto_citado_no_cuenta(self):
        cuerpo = "### P-0001: Algo\n> - [x] Aprobar\n- [ ] Aprobar\n- [ ] Descartar\n"
        self.assertEqual(decisiones.de_casillas(cuerpo), {})

    def test_comentarios_solo_del_dueno(self):
        comentarios = [{"user": {"login": "Jdpachon9"}, "body": "P-0004: aprobar, después de Navidad\nP-0005: me gusta"},
                       {"user": {"login": "otra"}, "body": "P-0006: aprobar"},
                       {"user": {"login": "jdpachon9"}, "body": "P-0007: aprobaría si baja el costo"}]
        r = decisiones.de_comentarios(comentarios, "Jdpachon9")
        self.assertEqual(r["P-0004"], ("aprobada", "después de Navidad"))
        self.assertEqual(r["P-0005"], (None, "me gusta"))
        self.assertNotIn("P-0006", r)
        self.assertEqual(r["P-0007"][0], None)

    def test_csv(self):
        r = decisiones.de_csv("id,decision,nota\nP-0001,aprobada,bien\np-0002,descartar,\nP-9,aprobada,x\n")
        self.assertEqual(r, {"P-0001": ("aprobada", "bien"), "P-0002": ("descartada", "")})


class PruebaPropuesta(unittest.TestCase):
    TEXTO = "El 70 % de los compradores usa alertas de precio antes de comprar un celular nuevo. Otra frase más."
    FUENTES = [{"id": "F1", "titulo": "t1", "medio": "m", "fecha": "2026-11-30", "enlace": "https://a", "texto": TEXTO},
               {"id": "F2", "titulo": "t2", "medio": "m", "fecha": "2026-11-29", "enlace": "https://b", "texto": None}]

    def crudo(self, **cambios):
        base = {"titulo": "Una mejora", "tendencia": "Pasa algo [F1] https://malo.com", "problema": "Un problema",
                "propuesta": "Hacer algo", "dinero": "Baja el costo por respuesta a la mitad (supuesto)",
                "metrica": "costo por respuesta con IA", "impacto": 5, "esfuerzo": "medio",
                "experimento": {"prueba": "Probar", "criterio_exito": "Bajar 20 %", "dias": 200},
                "riesgos": ["uno", "dos", "tres", "cuatro"],
                "evidencia": [{"fuente": "F1", "cita": "«el 70 %, de los compradores usa alertas de precio»"},
                              {"fuente": "F2", "cita": "una cita de un artículo del que solo hay titular"},
                              {"fuente": "F7", "cita": "una cita de un artículo que no existe"}],
                "dato_interno": "US$ 0,0012 por pedido"}
        base.update(cambios)
        return base

    def test_citas_comprobadas(self):
        self.assertTrue(verificar_cita("usa alertas de precio antes de comprar", self.TEXTO))
        self.assertFalse(verificar_cita("usa alertas de precio después de comprar", self.TEXTO))
        self.assertFalse(verificar_cita("usa alertas", self.TEXTO))              # muy corta para probar algo
        self.assertFalse(verificar_cita("usa alertas de precio antes de comprar", None))

    def test_limpia_y_verifica(self):
        vp = POR_ID["tecnologia"]
        p, avisos = validar(self.crudo(), vp, self.FUENTES, "Costo por pedido: US$ 0,0012 por pedido, medido.")
        self.assertEqual([e["verificada"] for e in p["evidencia"]], [True, False])
        self.assertEqual([f["id"] for f in p["fuentes"]], ["F1", "F2"])
        self.assertNotIn("texto", p["fuentes"][0])
        self.assertNotIn("https", p["tendencia"])
        self.assertTrue(p["metrica_conocida"] and p["dato_verificado"] and p["respaldo"])
        self.assertEqual((p["esfuerzo"], p["experimento"]["dias"], len(p["riesgos"])), ("M", 90, 3))
        self.assertTrue(any("F7" in a for a in avisos))

    def test_sin_respaldo(self):
        p, _ = validar(self.crudo(evidencia=[{"fuente": "F1", "cita": "una frase que el artículo nunca dijo"}],
                                  dato_interno="El 80 % vuelve"), POR_ID["tecnologia"], self.FUENTES,
                       "El 4 % vuelve y el 80 % compra")
        self.assertFalse(p["dato_verificado"] or p["respaldo"])

    def test_incompleta(self):
        with self.assertRaises(Incompleta):
            validar({"titulo": "solo esto"}, POR_ID["producto"], [], "")

    def test_sin_dinero_es_incompleta(self):
        with self.assertRaises(Incompleta) as error:
            validar(self.crudo(dinero=""), POR_ID["monetizacion"], self.FUENTES, "")
        self.assertIn("dinero", str(error.exception))

    def test_puntaje(self):
        p, _ = validar(self.crudo(), POR_ID["tecnologia"], self.FUENTES, "Costo: US$ 0,0012 por pedido.")
        p["revision"] = {"veredicto": "sin reparos"}
        ice = calcular(p)
        self.assertEqual((ice["impacto"], ice["confianza"], ice["facilidad"], ice["total"]), (5, 5, 3, 75))
        p2, _ = validar(self.crudo(metrica="Seguidores", evidencia=[], dato_interno="", esfuerzo="L",
                                   experimento={"prueba": "x", "criterio_exito": "que guste"}),
                        POR_ID["tecnologia"], self.FUENTES, "")
        p2["revision"] = {"veredicto": "con condiciones"}
        self.assertEqual(calcular(p2)["total"], 3 * 1 * 1)

    def test_revision(self):
        r = validar_revision([{"id": "P-0001", "veredicto": "Bloquear", "riesgo": ""},
                              {"id": "P-0002", "veredicto": "sin reparos"},
                              {"id": "P-0099", "veredicto": "bloquear", "riesgo": "x"}], {"P-0001", "P-0002"})
        self.assertEqual(r["P-0001"]["veredicto"], "con condiciones")  # bloquear sin motivo no vale
        self.assertEqual(r["P-0002"]["veredicto"], "sin reparos")
        self.assertNotIn("P-0099", r)


class PruebaInvestigacion(unittest.TestCase):
    GDELT_ES = {"articles": [
        {"url": "https://bloqueado.example/a", "title": "Uno bloqueado", "seendate": "20261125T120000Z",
         "domain": "bloqueado.example", "sourcecountry": "Colombia"},
        {"url": "https://corto.example/b", "title": "Uno corto", "seendate": "20261124T120000Z", "domain": "corto.example"},
        {"url": "https://diario.example/c", "title": "Artículo C", "seendate": "20261123T120000Z", "domain": "diario.example"}]}
    GDELT_EN = {"articles": [
        {"url": "https://news.example/d", "title": "Article D", "seendate": "20261126T080000Z", "domain": "news.example"},
        {"url": "http://inseguro.example/e", "title": "Sin https", "seendate": "20261126T080000Z"}]}

    @staticmethod
    def pagina(titulo):
        parrafos = "".join(f"<p>Párrafo {i} de la página de ejemplo {titulo}, con palabras suficientes para contar "
                           f"como texto real del artículo que lee la mesa en las pruebas.</p>" for i in range(1, 9))
        return f"<html><body><nav>Menú del sitio</nav><article>{parrafos}</article><script>x()</script></body></html>"

    def bajar(self, url):
        self.pedidas.append(url)
        if "api.gdeltproject.org" in url:
            return json.dumps(self.GDELT_ES if "spanish" in url else self.GDELT_EN), "application/json", url
        if url.endswith("/robots.txt"):
            if "bloqueado.example" in url:
                return "User-agent: *\nDisallow: /", "text/plain", url
            raise urllib.error.HTTPError(url, 404, "no existe", {}, None)
        if "corto.example" in url:
            return "<html><p>Muy corto.</p></html>", "text/html", url
        return self.pagina(url), "text/html; charset=utf-8", url

    def setUp(self):
        self.pedidas = []
        self.extractor = investigacion.extraer_texto
        investigacion.extraer_texto = investigacion.extraer_basico  # sin depender de librerías externas en las pruebas

    def tearDown(self):
        investigacion.extraer_texto = self.extractor

    def test_busca_lee_y_respeta_robots(self):
        tema = POR_ID["producto"]["temas"][0]
        fuentes, registro, avisos = investigacion.investigar(tema, ahora=datetime(2026, 12, 1, tzinfo=timezone.utc),
                                                             bajar=self.bajar, pausa=0)
        self.assertEqual([f["enlace"] for f in fuentes], ["https://news.example/d", "https://diario.example/c"])
        self.assertEqual([f["id"] for f in fuentes], ["F1", "F2"])
        self.assertNotIn("Menú", fuentes[0]["texto"])
        self.assertNotIn("https://bloqueado.example/a", self.pedidas)   # no se abrió: su robots.txt lo prohíbe
        self.assertEqual(registro["leidos"], 2)
        self.assertEqual(avisos, [])

    def test_si_gdelt_falla_quedan_titulares_que_no_se_citan(self):
        rss = """<rss><channel><item><title>Titular real - Diario</title><link>https://news.google.com/rss/articles/x</link>
<pubDate>Mon, 30 Nov 2026 10:00:00 GMT</pubDate><source url="https://diario.co">Diario</source></item></channel></rss>"""

        def bajar(url):
            if "gdelt" in url:
                return "Please limit requests to one every 5 seconds", "text/plain", url
            return rss, "application/xml", url
        fuentes, _, avisos = investigacion.investigar(POR_ID["producto"]["temas"][0],
                                                      ahora=datetime(2026, 12, 1, tzinfo=timezone.utc), bajar=bajar,
                                                      pausa=0)
        self.assertEqual([(f["titulo"], f["texto"]) for f in fuentes], [("Titular real", None)])
        self.assertTrue(any("GDELT" in a for a in avisos))
        self.assertIn("no se puede citar", investigacion.como_texto(fuentes))

    def test_extracto_prefiere_el_tema(self):
        texto_ = "\n".join(["Primer párrafo con ocho palabras o más para contar."] * 2 + [
            "Este párrafo no habla de nada importante pero es largo de verdad."] * 10 + [
            "Las alertas de precio ayudan a comprar el celular más barato hoy."])
        extracto = investigacion.extracto(texto_, ["alertas", "precio"], maximo=200)
        self.assertIn("alertas de precio", extracto)


class PruebaMediciones(unittest.TestCase):
    def setUp(self):
        self.carpeta = repo_de_prueba() / "asesorado"
        self.datos, _, _ = hoja_de_ejemplo()
        self.ahora = datetime(2026, 12, 1, 12, tzinfo=timezone.utc)

    def test_mediciones_con_datos_reales(self):
        m = instrumentos.medir(self.datos, self.ahora, self.carpeta, {"estrellas": 3, "forks": 1, "seguidores": 2})
        texto_ = {vp: instrumentos.como_texto(l) for vp, l in m.items()}
        self.assertIn("Inscritos al piloto: 12 personas en total", texto_["comun"])
        self.assertIn("compradores de minerales: 5; entidades financieras: 1", texto_["monetizacion"])
        self.assertIn("(dicen representar a 40 mineros)", texto_["monetizacion"])
        self.assertIn("Sí, me sirve: 3 (60 %)", texto_["monetizacion"])
        # Inscripciones de antes, en gramos de oro: 35 + 100 + 20 + 0 + 500 g (quien prefirió no decir no cuenta), a
        # $400.000 el gramo y con la comisión de 0,5 % del README
        self.assertIn("$262.000.000 al mes entre 5 respuestas (los rangos en gramos de oro se pasan a pesos a $400.000",
                      texto_["monetizacion"])
        self.assertIn("dejarían $1.310.000 al mes. Es un piso", texto_["monetizacion"])
        self.assertIn("Efectivo: 4 (67 %)", texto_["producto"])
        self.assertIn("3 en pruebas/", texto_["tecnologia"])
        self.assertIn("Inscritos sin autorización de datos registrada: 1 de 12", texto_["gobernanza"])
        self.assertIn("1 en total; 1 sin marcar como atendidos", texto_["gobernanza"])
        self.assertIn("0 posibles hallazgos", texto_["gobernanza"])
        self.assertIn("docs/privacidad.html: sí", texto_["gobernanza"])
        self.assertIn("no recibe depósitos ni presta dinero propio: sí", texto_["gobernanza"])
        self.assertIn("3 estrellas", texto_["marketing"])

    def test_pocas_respuestas_no_se_detallan(self):
        m = instrumentos.medir(self.datos, self.ahora, self.carpeta, None)
        financieras = next(l for l in m["monetizacion"] if "entidades financieras, ¿atienden" in l["etiqueta"])
        self.assertIn("con menos de 5 no se muestra", financieras["valor"])
        self.assertNotIn("Solo algunos", financieras["valor"])
        publico = json.dumps(m, ensure_ascii=False)
        self.assertNotIn("Persona de ejemplo", publico)             # ni nombres
        self.assertNotIn("573", publico)                            # ni teléfonos
        self.assertNotIn("Municipio de ejemplo", publico)           # ni municipios

    def test_inscripciones_de_cualquier_mineral_en_pesos(self):
        filas = [{"fecha": "2026-12-07 10:00", "perfil": "Minero con título", "mineral": m, "venta_mes": v,
                  "pago": "Efectivo", "negado": "Sí", "credito_para": "Capital de trabajo"}
                 for m, v in [("Oro", "De $5 a 20 millones"), ("Carbón", "Más de $100 millones"),
                              ("Esmeraldas u otras gemas", "Menos de $5 millones"), ("Carbón", "De $20 a 100 millones"),
                              ("Oro", "De $5 a 20 millones"), ("Arenas, gravas, arcillas", "Prefiero no decir")]]
        filas += [{"fecha": "2026-12-07 11:00", "perfil": "Comprador de minerales", "mineral": "Esmeraldas u otras gemas",
                   "compra_mes": c, "origen_util": "Sí, me sirve"}
                  for c in ("De $50 a 200 millones", "De $200 a 1.000 millones", "Más de $1.000 millones",
                            "Menos de $50 millones", "De $50 a 200 millones")]
        encabezado = sorted({c for f in filas for c in f})
        datos = uso.preparar({"inscritos": (encabezado, filas), "mensajes": (["fecha"], []), "solicitudes": (["fecha"], [])})
        m = instrumentos.medir(datos, self.ahora, self.carpeta, None)
        texto_ = {vp: instrumentos.como_texto(l) for vp, l in m.items()}
        self.assertIn("compradores de minerales: 5", texto_["monetizacion"])
        self.assertIn("Qué minerales compran: 5 respuestas: Esmeraldas u otras gemas: 5 (100 %)", texto_["monetizacion"])
        # 50 + 200 + 1.000 + 0 + 50 millones
        self.assertIn("sumando el mínimo de cada rango: $1.300.000.000 (un piso", texto_["monetizacion"])
        # 5 + 100 + 0 + 20 + 5 millones, sin pasar por gramos
        self.assertIn("$130.000.000 al mes entre 5 respuestas; con la comisión de 0,5 %", texto_["monetizacion"])
        self.assertIn("Qué mineral explotan: 6 respuestas: Oro: 2 (33 %); Carbón: 2 (33 %)", texto_["producto"])
        self.assertIn("Cómo les pagan hoy lo que venden", texto_["producto"])

    def test_piso_en_pesos(self):
        self.assertEqual([instrumentos.piso_en_pesos(t) for t in
                          ("Menos de $5 millones", "De $5 a 20 millones", "De $200 a 1.000 millones",
                           "Más de $1.000 millones", "Prefiero no decir", "De 35 a 100 g", "")],
                         [0.0, 5e6, 2e8, 1e9, None, None, None])

    def test_piso_en_gramos(self):
        self.assertEqual([instrumentos.piso_en_gramos(t) for t in
                          ("Menos de 35 g", "De 35 a 100 g", "De 500 g a 2 kg", "De 2 a 10 kg", "Más de 2 kg",
                           "Prefiero no decir", "")], [0.0, 35.0, 500.0, 2000.0, 2000.0, None, None])

    def test_sin_hoja_lo_dice(self):
        m = instrumentos.medir(None, self.ahora, self.carpeta, None)
        self.assertIn("no está conectada", instrumentos.como_texto(m["producto"]))
        self.assertIn("no se pudo consultar", instrumentos.como_texto(m["marketing"]))

    def test_secretos_sin_mostrar_el_dato(self):
        clave = "AIza" + "x" * 35
        (self.carpeta / "config.py").write_text(f"modelo = 'x'\nCLAVE = '{clave}'\n")
        hallazgos, revisados = instrumentos.buscar_secretos(self.carpeta)
        self.assertEqual(hallazgos, ["una clave de Google en config.py, línea 2"])
        self.assertNotIn(clave, " ".join(hallazgos))


class PruebaExpediente(unittest.TestCase):
    def test_lee_el_repositorio_real(self):
        carpeta = repo_de_prueba() / "asesorado"
        por_vp, procedencia = expediente.leer(carpeta, "dueno/producto", "el proyecto")
        self.assertIn("## Modelo de negocio y ruta regulatoria", por_vp["monetizacion"])
        self.assertNotIn("## Modelo de negocio y ruta regulatoria", por_vp["producto"])
        self.assertIn("- Minero con título: regalías 4 %, fondo de cierre 3 %, cuota del crédito 12 %", por_vp["producto"])
        self.assertIn("El reparto no tiene hoy un rubro para el proyecto", por_vp["monetizacion"])
        self.assertIn("«¿Cuánto cuesta?»: «Para el minero, registrarse no cuesta.", por_vp["marketing"])
        self.assertIn("Modelo de IA de las preguntas libres: gemini-de-ejemplo", por_vp["tecnologia"])
        self.assertIn("# Expediente del proyecto", por_vp["gobernanza"])
        self.assertEqual(procedencia["repositorio"], "dueno/producto")
        self.assertIn("las reglas de reparto", procedencia["que_leyo"])

    def test_sin_repositorio_no_hay_sesion(self):
        with self.assertRaises(expediente.SinProducto):
            expediente.leer(Path(tempfile.mkdtemp()), "dueno/producto")

    def test_otro_repositorio_no_sirve(self):
        carpeta = repo_de_prueba() / "asesorado"
        subprocess.run(["git", "init", "-q", str(carpeta)], check=True)
        subprocess.run(["git", "-C", str(carpeta), "remote", "add", "origin", "https://github.com/Dueno/Otro.git"], check=True)
        with self.assertRaises(expediente.SinProducto):
            expediente.leer(carpeta, "dueno/producto")
        expediente.leer(carpeta, "dueno/otro")  # el mismo repositorio, con otras mayúsculas, sí sirve


class PruebaUsoDelProducto(unittest.TestCase):
    def test_conversaciones_validas(self):
        larga = [f"mensaje {k}" for k in range(12)]
        crudo = {"conversaciones": ["  hola  ", "HOLA", larga, "", 7, "x" * 600]}
        conversaciones = uso_producto.validar_pedidos(crudo, 10)
        self.assertEqual(conversaciones, [["hola"], larga[:config.MAX_MENSAJES_POR_CONVERSACION], ["x" * 400]])

    def test_repite_lo_que_fallo_y_completa(self):
        vp, tema = POR_ID["producto"], POR_ID["producto"]["temas"][0]
        conversaciones = uso_producto.escribir_pedidos(vp, tema, MotorDeEjemplo(), ModeloDeEjemplo(), 5,
                                                       [["nevera de 300 litros"]])
        self.assertEqual(len(conversaciones), 5)
        self.assertEqual(conversaciones[0], ["nevera de 300 litros"])

    def test_cuota_del_dia(self):
        def agotada(i, m):
            raise RuntimeError("429 RESOURCE_EXHAUSTED quotaId: GenerateRequestsPerDayPerProjectPerModel-FreeTier")
        llamador = uso_producto.Llamador(por_minuto=1000, consultar=agotada)
        with self.assertRaises(uso_producto.SinCuota):
            llamador("i", "m")
        self.assertIn("cuota", llamador.agotada)
        with self.assertRaises(uso_producto.SinCuota):
            llamador("i", "m")
        self.assertEqual(llamador.uso["consultas"], 1)  # después del freno no gasta más

    def test_tope_reparte_por_igual(self):
        pedidos = {vp["id"]: [[f"mensaje {k} de {vp['id']}"] for k in range(10)] for vp in VPS}
        resultados = uso_producto.hacer_pedidos(pedidos, MotorDeEjemplo(), llamador_de_ejemplo(tope=20), hilos=1)
        self.assertEqual(sorted(len(v) for v in resultados.values()), [4, 4, 4, 4, 4])

    def test_lo_que_vio(self):
        pedidos = {"producto": [["¿cuánto cobran por lote?"], ["nevera grande"], ["hola", "quiero inscribirme"]]}
        lista = uso_producto.hacer_pedidos(pedidos, MotorDeEjemplo(), llamador_de_ejemplo(), hilos=2)["producto"]
        texto_ = instrumentos.como_texto(uso_producto.resumir(lista, repetidos=2))
        self.assertIn("Conversaciones con el chat hoy: 3, con 4 mensajes", texto_)
        self.assertIn("no supo responder: 1", texto_)
        self.assertIn("hablaban de plata (precios, comisiones, pagos, ganancias): 1; el chat no supo responder 0", texto_)
        self.assertIn("repitió tal cual: 2; hoy siguen fallando 1", texto_)
        fuentes = uso_producto.fuentes_de_uso(uso_producto.ejemplos(lista), 7)
        self.assertEqual((fuentes[0]["id"], fuentes[0]["clase"]), ("U-007", "no supo responder"))
        self.assertTrue(verificar_cita("Respuesta de ejemplo número uno para nevera grande", fuentes[0]["texto"]))
        self.assertEqual(uso_producto.fallas_para_repetir(lista), [["nevera grande"]])

    def test_con_el_chat_real(self):
        """Conversa con el chat de verdad, desde el repositorio del proyecto, con el modelo caído: así se comprueba que
        la mesa sabe cargarlo y leer sus respuestas sin gastar consultas. Se salta si el repositorio no está."""
        carpeta = Path(os.environ.get("MESA_PRODUCTO_PRUEBA") or RAIZ / "asesorado")
        if not (carpeta / "bot" / "flujo.py").exists():
            self.skipTest("no está el repositorio del proyecto")
        motor = uso_producto.Motor(carpeta)

        def caido(i, m):
            raise RuntimeError("sin red en las pruebas")
        llamador = uso_producto.Llamador(por_minuto=1000, consultar=caido)
        llamador.dormir = lambda segundos: None
        pedidos = {"monetizacion": [
            ["hola", "Simular una venta", "Oro", "Con título", "28", "Sin crédito"],
            ["¿cuánto cobran por cada lote?"],
            ["hola", "Inscribirme al piloto", "si", "Comprador de minerales", "Ana Pérez", "Muzo, Boyacá",
             "Esmeraldas u otras gemas", "De $50 a 200 millones", "Sí, me sirve"],
            ["hola", "Simular una venta", "Carbón", "muchas", "30", "300 mil", "Sin crédito"]]}
        lista = uso_producto.hacer_pedidos(pedidos, motor, llamador, hilos=1)["monetizacion"]
        self.assertEqual(len(lista), 4)
        self.assertEqual([uso_producto.clasificar(it) for it in lista],
                         ["simuló una venta", "respondió una pregunta frecuente", "completó la inscripción",
                          "no entendió una respuesta"])  # «muchas» no es una cantidad: el chat la vuelve a pedir
        self.assertTrue(lista[3]["turnos"][-1]["evento"]["simulacion"])
        self.assertTrue(lista[1]["turnos"][0]["evento"]["pregunta_precio"])
        self.assertEqual(lista[2]["turnos"][-1]["evento"]["inscripcion"], "Comprador de minerales")
        self.assertIn("Conversaciones con el chat hoy: 4", instrumentos.como_texto(uso_producto.resumir(lista)))


# ------------------------------------------------------------------ La reunión de punta a punta

class PruebaReunion(unittest.TestCase):
    def setUp(self):
        self.carpeta = repo_de_prueba()
        self.gh = GitHubDeEjemplo()
        self.consultas = config.CONSULTAS_POR_VP
        config.CONSULTAS_POR_VP = 6

    def tearDown(self):
        config.CONSULTAS_POR_VP = self.consultas
        shutil.rmtree(self.carpeta, ignore_errors=True)

    def test_tres_sesiones(self):
        # Sesión 1: Tecnología responde a medias, Monetización no se apoya en nada la primera vez y Gobernanza nunca.
        m1 = ModeloDeEjemplo(dia=1, incompleta="tecnologia", sin_respaldo_una_vez={"monetizacion"},
                             sin_respaldo_siempre={"gobernanza"}, titulo_raro="<script>alert(1)</script> @alguien")
        a1 = sesion(self.carpeta, 1, m1, self.gh)
        por_vp = {p["vp"]: p for p in a1["propuestas"]}
        self.assertEqual(len(a1["propuestas"]), 5)
        self.assertEqual(m1.uso["consultas"], 14)  # 5 listas de conversaciones, 5 propuestas, 1 a medias, 2 sin respaldo y 1 revisión
        self.assertEqual(a1["uso"]["resumen"]["pedidos"], 5 * config.CONSULTAS_POR_VP)
        self.assertEqual(a1["uso"]["resumen"]["unidad"], "conversaciones")
        self.assertTrue((self.carpeta / a1["uso"]["resumen"]["archivo"]).exists())
        uso_producto_ = [e for e in por_vp["producto"]["evidencia"] if e.get("tipo") == "uso"]
        self.assertTrue(uso_producto_ and uso_producto_[0]["verificada"])
        self.assertIn("prueba verificada en su uso de Mary, el chat de Quilate", por_vp["producto"]["ice"]["explicacion"])
        self.assertIn("tuvieron 30 conversaciones con Mary, el chat de Quilate", a1["resumen"])
        self.assertIn("en sus conversaciones con Mary, el chat de Quilate", a1["resumen"])
        self.assertTrue(por_vp["monetizacion"]["respaldo"])
        self.assertTrue(por_vp["monetizacion"]["dinero"].startswith("Supuesto:"))
        self.assertFalse(por_vp["gobernanza"]["respaldo"])
        self.assertNotIn(por_vp["gobernanza"]["id"], a1["para_hoy"])      # sin respaldo no se decide hoy
        self.assertEqual(por_vp["marketing"]["estado"], "bloqueada")
        self.assertNotIn(por_vp["marketing"]["id"], a1["para_hoy"])
        self.assertTrue(por_vp["tecnologia"]["dato_verificado"])           # copiada del README
        self.assertFalse(por_vp["marketing"]["dato_verificado"])
        self.assertTrue(por_vp["producto"]["dato_verificado"])             # copiada de sus mediciones
        self.assertEqual([(e["tipo"], e["verificada"]) for e in por_vp["producto"]["evidencia"]],
                         [("articulo", True), ("articulo", False), ("uso", True)])
        self.assertEqual(por_vp["producto"]["evidencia"][0]["medio"], "ejemplo.org")
        self.assertTrue(all(f["id"].startswith("F") for f in por_vp["producto"]["fuentes"]))  # el uso no se lista como artículo
        ice = {p["id"]: p["ice"]["total"] for p in a1["propuestas"]}
        self.assertEqual([ice[i] for i in a1["para_hoy"]], sorted((ice[i] for i in a1["para_hoy"]), reverse=True))
        self.assertIn("leyeron 10 artículos", a1["resumen"])
        self.assertEqual(a1["lecturas"]["hoja"]["inscritos"], 12)
        self.assertEqual(a1["producto"]["chat"], "Mary, el chat de Quilate")
        sistema_monetizacion = next(s for s, c in m1.pedidos if "Eres la VP de Monetización de una mesa" in s)
        self.assertIn("El foco de la mesa, puesto por el dueño: Cómo gana dinero el proyecto", sistema_monetizacion)
        self.assertIn('"dinero"', sistema_monetizacion)

        cuerpo = self.gh.issues[0]["body"]
        self.assertEqual(cuerpo.count("- [ ] Aprobar"), 4)        # la bloqueada no se decide
        self.assertIn("> Dinero: Supuesto:", cuerpo)
        self.assertNotIn("@alguien", cuerpo)                     # sin menciones que avisen a nadie
        pagina = (self.carpeta / "sitio" / "index.html").read_text(encoding="utf-8")
        self.assertNotIn("<script>alert", pagina)
        self.assertIn("&lt;script&gt;", pagina)
        self.assertIn("Lo que midió cada vicepresidencia", pagina)
        self.assertIn("Lo que vio cada vicepresidencia usando Mary, el chat de Quilate", pagina)
        self.assertIn("<dt>El dinero</dt>", pagina)
        self.assertIn("No aparece tal cual en su fuente", pagina)
        self.assertIn('id="U-', pagina)
        self.assertNotIn("PriceX", pagina)
        self.assertTrue((self.carpeta / "sitio" / "marca" / "quilate.svg").exists())
        estado = json.loads((self.carpeta / "estado" / "bandido.json").read_text())
        self.assertEqual(estado["marketing"][por_vp["marketing"]["tema"]]["b"], 1.5)

        # Se repite el mismo día sin forzar: no hay segunda acta.
        self.assertIsNone(sesion(self.carpeta, 1, ModeloDeEjemplo(), self.gh))

        # El dueño decide desde el celular: dos casillas y dos comentarios (uno de otra persona, que no cuenta).
        ids = [p["id"] for p in a1["propuestas"] if p["estado"] == "pendiente"]
        issue = self.gh.issues[0]
        issue["body"] = marcar(marcar(issue["body"], ids[0], "Aprobar"), ids[1], "Descartar")
        issue["comments"] = 2
        issue["_comentarios"] = [{"user": {"login": "dueno"}, "body": f"{ids[2]}: aprobar, buena idea"},
                                 {"user": {"login": "intruso"}, "body": f"{ids[3]}: aprobar"}]

        # Sesión 2: Marketing repite su idea y debe cambiarla.
        os.environ["GITHUB_REPOSITORY"] = "dueno/mesa"
        try:
            m2 = ModeloDeEjemplo(dia=2, repetir="marketing")
            a2 = sesion(self.carpeta, 2, m2, self.gh)
        finally:
            os.environ.pop("GITHUB_REPOSITORY", None)
        memoria = Memoria(self.carpeta / "estado")
        estados = {p["id"]: p["estado"] for p in memoria.propuestas}
        lecturas = instrumentos.como_texto(a2["uso"]["por_vp"]["producto"]["lecturas"])
        self.assertIn("habían fallado y repitió tal cual: 2; hoy siguen fallando 2", lecturas)
        self.assertEqual([estados[i] for i in ids], ["aprobada", "descartada", "aprobada", "pendiente"])
        self.assertEqual(memoria.buscar(ids[2])["nota"], "buena idea")
        self.assertEqual(memoria.buscar(ids[2])["producto"], "Jdpachon9/quilate")
        self.assertIn("se aprobaron 2 y se descartó 1", a2["resumen"])
        self.assertTrue(any("se parece mucho" in c for _, c in m2.pedidos))
        self.assertTrue(all(v["tema"] != next(x["tema"] for x in a1["vps"] if x["vp"] == v["vp"]) for v in a2["vps"]))
        vieja = (self.carpeta / "sitio" / "actas" / f"{a1['clave']}.html").read_text(encoding="utf-8")
        self.assertIn("Nota del dueño: «buena idea»", vieja)

        # Sesión 9: el issue 1 venció; lo que quedó pendiente se cierra sin decisión.
        a9 = sesion(self.carpeta, 9, ModeloDeEjemplo(dia=9), self.gh)
        memoria = Memoria(self.carpeta / "estado")
        self.assertEqual(memoria.buscar(ids[3])["estado"], "sin_decision")
        self.assertIn(1, self.gh.cerrados)
        self.assertEqual(a9["numero"], 3)

    def test_cambio_de_producto(self):
        """La mesa venía de asesorar a PriceX: sus ideas no se mezclan con las del proyecto nuevo y sus actas se siguen
        viendo bien, con su logo y sus temas de entonces."""
        estado = self.carpeta / "estado"
        estado.mkdir()
        (estado / "propuestas.jsonl").write_text(json.dumps({
            "id": "P-0001", "sesion": "2026-11-30", "fecha": "2026-11-30", "vp": "monetizacion", "vp_corto": "Monetización",
            "tema": "afiliados", "titulo": "Idea vieja de comisiones de afiliados", "resumen": "x",
            "texto_comparable": "Idea vieja de comisiones de afiliados", "ice": 40, "estado": "pendiente", "nota": "",
            "issue": None}, ensure_ascii=False) + "\n", encoding="utf-8")
        (estado / "mesa.json").write_text(json.dumps({"sesiones": 4, "ultimo_tema": {"monetizacion": "afiliados"},
                                                      "ultima_sesion": "2026-11-30",
                                                      "fallas_de_uso": {"producto": [["tele de 55"]]}}))
        (self.carpeta / "actas").mkdir()
        shutil.copy(RAIZ / "actas" / "2026-12-04.json", self.carpeta / "actas" / "2026-12-04.json")
        modelo = ModeloDeEjemplo()
        a = sesion(self.carpeta, 2, modelo, self.gh)
        self.assertTrue(any("Desde esta sesión la mesa asesora Quilate" in x for x in a["avisos"]))
        self.assertFalse(any("Idea vieja de comisiones" in c for _, c in modelo.pedidos))
        self.assertFalse(any("tele de 55" in str(t) for t in modelo.pedidos))
        self.assertEqual(a["numero"], 5)
        vieja = (self.carpeta / "sitio" / "actas" / "2026-12-04.html").read_text(encoding="utf-8")
        self.assertIn("PriceX", vieja)
        self.assertIn("Comisiones de afiliados", vieja)
        self.assertTrue((self.carpeta / "sitio" / "marca" / "pricex-logo.png").exists())

    def test_json_invalido_se_pide_de_nuevo(self):
        from mesa.llm import JSONInvalido

        class Torpe(ModeloDeEjemplo):
            def json(self, sistema, contenido):
                if ("Eres la VP de Producto de una mesa" in sistema and "no era JSON" not in contenido):
                    self.uso["consultas"] += 1
                    raise JSONInvalido("la respuesta no era JSON válido")
                return super().json(sistema, contenido)
        self.assertEqual(len(sesion(self.carpeta, 1, Torpe(), self.gh)["propuestas"]), 5)

    def test_sin_modelo_no_hay_acta(self):
        class Caido(ModeloDeEjemplo):
            def json(self, sistema, contenido):
                from mesa.llm import ErrorDelModelo
                raise ErrorDelModelo("Gemini no respondió (429)")
        with self.assertRaises(Exception):
            sesion(self.carpeta, 1, Caido(), self.gh)
        self.assertFalse(list((self.carpeta / "actas").glob("*.json")))

    def test_sin_el_producto_real_no_hay_sesion(self):
        shutil.rmtree(self.carpeta / "asesorado")
        with self.assertRaises(expediente.SinProducto):
            sesion(self.carpeta, 1, ModeloDeEjemplo(), self.gh)

    def test_pagina_vacia(self):
        from mesa.producto import leer
        sitio = actas.construir_sitio(self.carpeta, leer(self.carpeta / "producto" / "quilate.md"), {}, "https://x")
        pagina = (sitio / "index.html").read_text(encoding="utf-8")
        self.assertIn("Todavía no hay actas", pagina)
        self.assertIn("Ver la app de Quilate", pagina)


if __name__ == "__main__":
    unittest.main()
