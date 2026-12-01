"""Pruebas del código, sin internet ni Gemini.

Para comprobar las reglas sin gastar consultas, estas pruebas usan respuestas y textos de ejemplo escritos a mano, que
viven solo en este archivo: nunca se publican, nunca alimentan un acta y no cuentan como resultado. Las actas reales
salen únicamente de la sesión diaria, con Gemini, los artículos que lee la mesa y los datos reales de PriceX.

Correr desde la raíz del repositorio: python -m unittest discover -s pruebas -v
"""
import json
import os
import re
import shutil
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
for _variable in ("GITHUB_REPOSITORY", "GITHUB_REPOSITORY_OWNER", "GITHUB_STEP_SUMMARY", "GITHUB_TOKEN", "GITHUB_API_URL"):
    os.environ.pop(_variable, None)
from mesa.bandido import Bandido  # noqa: E402
from mesa.memoria import Memoria  # noqa: E402
from mesa.propuesta import Incompleta, validar, validar_revision, verificar_cita  # noqa: E402
from mesa.puntaje import calcular  # noqa: E402
from mesa.vps import POR_ID, VPS  # noqa: E402

BOGOTA = ZoneInfo("America/Bogota")

# ------------------------------------------------------------------ Ejemplos escritos a mano (solo para las pruebas)

README_DE_EJEMPLO = """# Producto de ejemplo para las pruebas

**Proyecto de portafolio · No afiliado a Mercado Libre**

> **En corto:** texto de ejemplo. Costo por pedido: US$ 0,0012 (unos $4).

## 1. El problema
Ejemplo del problema.

## 2. Para quién
Ejemplo de usuarios.

## 3. Qué hace
Ejemplo de lo que hace.

## 4. El equipo de agentes
Ejemplo del equipo.

## 6. Resultados
Ejemplo de resultados: 59 de 59.

## 7. Caso de negocio
Comisión de afiliado: 4 % por venta.

## 8. Cómo lo lanzaría
Ejemplo de lanzamiento.

## 9. Gobierno y seguridad
Ejemplo de controles.
"""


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


def filas_de_ejemplo():
    filas = []
    for i in range(10):
        filas.append({"momento": f"2026-11-{24 + i % 7:02d}T{14 + i % 5:02d}:00:00+00:00", "origen": "visitante",
                      "sesion": f"s{i // 2}", "accion": "recomendar" if i % 3 else "preguntar",
                      "situacion": "recomendar" if i % 3 == 1 else ("fuera_de_presupuesto" if i % 3 == 2 else ""),
                      "producto": "celular" if i % 2 else "televisor", "presupuesto": str(1_000_000 + 100_000 * i),
                      "brecha": "200000" if i % 3 == 2 else "", "consultas": "2", "costo_usd": "0.0012",
                      "segundos_modelo": str(3 + i % 3), "version": "v2", "descartes_otro_producto": "4",
                      "interprete_usado": "1", "interprete_fallo": "1" if i == 0 else "0"})
    filas.append({"momento": "2026-11-29T10:00:00Z", "origen": "prueba", "sesion": "x"})
    encabezado = sorted({c for f in filas for c in f})
    return encabezado, uso.visitantes(filas), {"filas": len(filas), "visitantes": 10}, None


class ModeloDeEjemplo:
    """Responde con la forma de Gemini y propuestas fijas por vicepresidencia. Solo existe en las pruebas."""

    IDEAS = {
        "monetizacion": ("Cobrar una comisión visible por cada compra", "afiliados comisión venta ingreso",
                         "Mostrar junto al precio cuánto gana PriceX por la venta y medir si cambia la compra."),
        "producto": ("Avisar cuando baje el precio de lo que buscaste", "aviso rebaja correo seguimiento",
                     "Guardar el pedido con permiso de la persona y escribirle cuando aparezca una opción más barata."),
        "tecnologia": ("Guardar en caché las búsquedas repetidas del catálogo", "caché latencia servidor tokens",
                       "Reusar la respuesta del catálogo durante una hora para las búsquedas idénticas."),
        "gobernanza": ("Publicar una página de transparencia sobre la IA", "transparencia explicación reglas auditoría",
                       "Explicar en una página qué hace la IA, qué hacen las reglas y qué datos se guardan."),
        "marketing": ("Grabar videos cortos comparando precios reales", "videos redes alcance creadores",
                      "Publicar tres videos semanales con comparaciones hechas en la página en vivo."),
    }
    OTRAS = {
        "monetizacion": ("Plan pago para tiendas pequeñas", "suscripción tiendas plan mensual",
                         "Ofrecer a tiendas pequeñas un tablero de demanda por una cuota mensual."),
        "producto": ("Comparar dos opciones lado a lado", "tabla comparación lado diferencias",
                     "Agregar una tabla que ponga dos opciones juntas con sus diferencias marcadas."),
        "tecnologia": ("Medir cada día la calidad con un examen fijo", "examen diario calidad alarma",
                       "Correr cada noche diez pedidos de examen y avisar si baja el acierto."),
        "gobernanza": ("Borrar los registros de uso a los 90 días", "borrado registros plazo retención",
                       "Fijar un plazo de 90 días para los registros de uso y borrarlos solos."),
        "marketing": ("Alianza con creadores de tecnología", "alianza creadores reseñas código",
                      "Dar a cinco creadores un código para que prueben PriceX en sus reseñas."),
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
            veredictos = {"VP de Monetización": ("con condiciones", "", "Mostrar la comisión al lado del precio"),
                          "VP de Marketing y Comercial": ("bloquear", "Pide guardar el texto de los mensajes", "")}
            return [{"id": pid, "veredicto": veredictos.get(nombre, ("sin reparos", "", ""))[0],
                     "riesgo": veredictos.get(nombre, ("", "", ""))[1],
                     "condicion": veredictos.get(nombre, ("", "", ""))[2]} for pid, nombre in ids]
        vp = next(v for v in VPS if f"Eres la {v['nombre']} " in sistema)
        if "vas a usar PriceX tú misma" in sistema:
            n = int(re.search(r"Escribe (\d+) pedidos", sistema).group(1))
            return {"pedidos": [f"pedido {k} de {vp['corto']} dia {self.dia}" + (" nevera" if k % 3 == 0 else "")
                                for k in range(n)] + [["primer mensaje de ejemplo", "¿y en azul?"]]}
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
        medida = re.search(r"últimos 7 días: ([^\n]+)", contenido)
        if sin_respaldo or not leidos:
            evidencia, dato = [{"fuente": "F1", "cita": "una frase que ningún artículo de ejemplo dijo nunca"}], ""
        else:
            fid, texto_ = leidos[0]
            evidencia = [{"fuente": fid, "cita": "«" + texto_.split(". ")[0] + "»"}, {"fuente": "F3", "cita": "x " * 8}]
            caso = re.search(r"^\[(U-\d{3})\] \([^)]*\) Pedido: «[^»]*» → PriceX: «([^»]*)»", contenido, re.M)
            if caso and vp["id"] != "gobernanza":
                evidencia.append({"fuente": caso.group(1), "cita": caso.group(2)})
            dato = ("Costo por pedido: US$ 0,0012 (unos $4)" if vp["id"] == "tecnologia" else
                    "El 80 % de los visitantes vuelve" if vp["id"] == "marketing" else
                    medida.group(1) if medida and vp["id"] == "producto" else "")
        return {
            "titulo": titulo,
            "tendencia": "Los artículos muestran un cambio en el tema [F1]. Más detalle en https://ejemplo.com/nota",
            "evidencia": evidencia + [{"fuente": "F99", "cita": "fuente inventada por el modelo de ejemplo"}],
            "problema": f"Hoy falta {palabras_}.",
            "propuesta": propuesta,
            "metrica": vp["metricas"][0] if vp["id"] != "marketing" else "Seguidores en redes",
            "impacto": 4, "esfuerzo": "S" if vp["id"] == "producto" else "M",
            "experimento": {"prueba": "Una semana con la mitad de las visitas.",
                            "criterio_exito": "Subir 10 % frente a la otra mitad" if vp["id"] != "gobernanza" else "",
                            "dias": 14},
            "riesgos": ["Que pocos visitantes lo usen"],
            "dato_interno": dato,
        }


class MotorDeEjemplo:
    """Hace las veces de PriceX en las pruebas: responde con eventos de ejemplo y gasta una consulta por mensaje."""
    productos, ciudades = ["celular", "televisor"], ["Bogotá", "Ibagué"]

    def atender(self, turnos, llamar, sesion):
        salida = []
        for texto_ in turnos:
            llamar("instrucciones", texto_)
            falla = "nevera" in texto_
            salida.append({"pedido": texto_, "respuesta": f"Respuesta de ejemplo número uno para {texto_}",
                           "primera": None,
                           "evento": {"producto": None if falla else "celular", "accion": "recomendar",
                                      "situacion": "sin_resultados" if falla else "recomendar", "consultas": 2,
                                      "segundos_modelo": 3.0, "costo_usd": 0.0012,
                                      "agentes": {"Intérprete": {"usado": 1}}, "descartes": {"otro_producto": 2}}})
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
    (producto / "resultados" / "gemini").mkdir(parents=True)
    (producto / "README.md").write_text(README_DE_EJEMPLO, encoding="utf-8")
    (producto / "resultados" / "gemini" / "resumen.json").write_text(json.dumps({
        "fecha_corrida": "2026-11-26T20:46:48",
        "resumenes": {"v2, pedidos": {"recomendables": 25, "top1": 25, "graves": 0, "segundos_mediana": 4.01}}}))
    (producto / "app.py").write_text("MAX_CARACTERES = 300\nMAX_MENSAJES_SESION = 20\nMAX_MENSAJES_DIA = 300\n")
    (producto / ".gitignore").write_text(".streamlit/secrets.toml\n")
    return carpeta


def sesion(carpeta, dia, modelo, gh, uso_real=None):
    ahora = datetime(2026, 12, 1, 6, 20, tzinfo=BOGOTA) + timedelta(days=dia - 1)
    gh._creado = ahora.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return reunion.sesionar(raiz=carpeta, modelo=modelo, gh=gh, ahora=ahora,
                            uso_real=uso_real or filas_de_ejemplo(), investigar=investigar_de_ejemplo,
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
                "propuesta": "Hacer algo", "metrica": "costo por pedido", "impacto": 5, "esfuerzo": "medio",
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
        self.encabezado, self.filas, _, _ = filas_de_ejemplo()
        self.ahora = datetime(2026, 12, 1, 12, tzinfo=timezone.utc)

    def test_solo_visitantes(self):
        self.assertEqual(len(self.filas), 10)

    def test_mediciones_con_datos_reales(self):
        m = instrumentos.medir(self.filas, self.encabezado, self.ahora, self.carpeta,
                               {"estrellas": 3, "forks": 1, "seguidores": 2})
        texto_ = {vp: instrumentos.como_texto(l) for vp, l in m.items()}
        self.assertIn("10 mensajes en 5 sesiones", texto_["comun"])
        self.assertIn("10 mensajes; 10 con un producto entendido", texto_["producto"])
        self.assertIn("Intérprete: 1 de 11 (9 %)", texto_["tecnologia"])
        self.assertIn("comisión de 4 %", texto_["monetizacion"])
        self.assertIn("3 estrellas", texto_["marketing"])
        self.assertIn("0 posibles hallazgos", texto_["gobernanza"])
        self.assertIn("no está afiliado a Mercado Libre: sí", texto_["gobernanza"])

    def test_sin_hoja_lo_dice(self):
        m = instrumentos.medir(None, None, self.ahora, self.carpeta, None)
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
        por_vp, procedencia = expediente.leer(carpeta, "dueno/producto")
        self.assertIn("## 7. Caso de negocio", por_vp["monetizacion"])
        self.assertNotIn("## 7. Caso de negocio", por_vp["producto"])
        self.assertIn("v2, pedidos: mejor opción en el primer puesto en 25 de 25", por_vp["tecnologia"])
        self.assertIn("mensajes con IA por visita: 20", por_vp["marketing"])
        self.assertEqual(procedencia["repositorio"], "dueno/producto")

    def test_sin_repositorio_no_hay_sesion(self):
        with self.assertRaises(expediente.SinProducto):
            expediente.leer(Path(tempfile.mkdtemp()), "dueno/producto")


class PruebaUsoDelProducto(unittest.TestCase):
    def test_pedidos_validos(self):
        crudo = {"pedidos": ["  tele de 55  ", "TELE DE 55", ["celular", "¿y en azul?", "tercero"], "", 7, "x" * 400]}
        pedidos = uso_producto.validar_pedidos(crudo, 10)
        self.assertEqual(pedidos, [["tele de 55"], ["celular", "¿y en azul?"], ["x" * 300]])

    def test_repite_lo_que_fallo_y_completa(self):
        vp, tema = POR_ID["producto"], POR_ID["producto"]["temas"][0]
        pedidos = uso_producto.escribir_pedidos(vp, tema, MotorDeEjemplo(), ModeloDeEjemplo(), 5,
                                                [["nevera de 300 litros"]])
        self.assertEqual(len(pedidos), 5)
        self.assertEqual(pedidos[0], ["nevera de 300 litros"])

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
        pedidos = {vp["id"]: [[f"pedido {k} de {vp['id']}"] for k in range(10)] for vp in VPS}
        resultados = uso_producto.hacer_pedidos(pedidos, MotorDeEjemplo(), llamador_de_ejemplo(tope=20), hilos=1)
        self.assertEqual(sorted(len(v) for v in resultados.values()), [4, 4, 4, 4, 4])

    def test_lo_que_vio(self):
        pedidos = {"producto": [["celular barato"], ["nevera grande"], ["primer mensaje", "¿y en azul?"]]}
        lista = uso_producto.hacer_pedidos(pedidos, MotorDeEjemplo(), llamador_de_ejemplo(), hilos=2)["producto"]
        texto_ = instrumentos.como_texto(uso_producto.resumir(lista, repetidos=2))
        self.assertIn("Pedidos hechos a PriceX hoy: 3 (1 conversación de dos mensajes)", texto_)
        self.assertIn("no encontró nada que cumpla: 1", texto_)
        self.assertIn("repitió tal cual: 2; hoy siguen fallando 1", texto_)
        fuentes = uso_producto.fuentes_de_uso(uso_producto.ejemplos(lista), 7)
        self.assertEqual((fuentes[0]["id"], fuentes[0]["clase"]), ("U-007", "no encontró nada que cumpla"))
        self.assertTrue(verificar_cita("Respuesta de ejemplo número uno para nevera grande", fuentes[0]["texto"]))
        self.assertEqual(uso_producto.fallas_para_repetir(lista), [["nevera grande"]])

    def test_con_el_pricex_real(self):
        """Corre el equipo de agentes de verdad, desde el repositorio de PriceX, con el modelo caído: así se comprueba
        que la mesa sabe cargarlo y leer sus respuestas sin gastar consultas. Se salta si el repositorio no está."""
        carpeta = Path(os.environ.get("MESA_PRICEX_PRUEBA") or RAIZ / "asesorado")
        if not (carpeta / "pricex" / "multiagente.py").exists():
            self.skipTest("no está el repositorio de PriceX")
        motor = uso_producto.Motor(carpeta)

        def caido(i, m):
            raise RuntimeError("sin red en las pruebas")
        llamador = uso_producto.Llamador(por_minuto=1000, consultar=caido)
        llamador.dormir = lambda segundos: None
        pedidos = {"producto": [["tele de 55 que no pase de 2 palos"], ["algo para regalar", "¿y algo más barato?"]]}
        lista = uso_producto.hacer_pedidos(pedidos, motor, llamador, hilos=1)["producto"]
        self.assertEqual(len(lista), 2)
        self.assertTrue(all(t["evento"]["origen"] == "mesa" for it in lista for t in it["turnos"]))
        self.assertTrue(lista[0]["turnos"][0]["respuesta"])
        self.assertIn("Pedidos hechos a PriceX hoy: 2", instrumentos.como_texto(uso_producto.resumir(lista)))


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
        self.assertEqual(m1.uso["consultas"], 14)  # 5 listas de pedidos, 5 propuestas, 1 a medias, 2 sin respaldo y 1 revisión
        self.assertEqual(a1["uso"]["resumen"]["pedidos"], 5 * config.CONSULTAS_POR_VP)
        self.assertTrue((self.carpeta / a1["uso"]["resumen"]["archivo"]).exists())
        uso_producto_ = [e for e in por_vp["producto"]["evidencia"] if e.get("tipo") == "uso"]
        self.assertTrue(uso_producto_ and uso_producto_[0]["verificada"])
        self.assertIn("prueba verificada en su uso de PriceX", por_vp["producto"]["ice"]["explicacion"])
        self.assertIn("le hicieron 30 pedidos a PriceX", a1["resumen"])
        self.assertIn("en sus conversaciones con PriceX", a1["resumen"])
        self.assertTrue(por_vp["monetizacion"]["respaldo"])
        self.assertFalse(por_vp["gobernanza"]["respaldo"])
        self.assertNotIn(por_vp["gobernanza"]["id"], a1["para_hoy"])      # sin respaldo no se decide hoy
        self.assertEqual(por_vp["marketing"]["estado"], "bloqueada")
        self.assertNotIn(por_vp["marketing"]["id"], a1["para_hoy"])
        self.assertTrue(por_vp["tecnologia"]["dato_verificado"])
        self.assertFalse(por_vp["marketing"]["dato_verificado"])
        self.assertTrue(por_vp["producto"]["dato_verificado"])             # cifra copiada de sus mediciones
        self.assertEqual([(e["tipo"], e["verificada"]) for e in por_vp["producto"]["evidencia"]],
                         [("articulo", True), ("articulo", False), ("uso", True)])
        self.assertEqual(por_vp["producto"]["evidencia"][0]["medio"], "ejemplo.org")
        self.assertTrue(all(f["id"].startswith("F") for f in por_vp["producto"]["fuentes"]))  # el uso no se lista como artículo
        ice = {p["id"]: p["ice"]["total"] for p in a1["propuestas"]}
        self.assertEqual([ice[i] for i in a1["para_hoy"]], sorted((ice[i] for i in a1["para_hoy"]), reverse=True))
        self.assertIn("leyeron 10 artículos", a1["resumen"])
        self.assertIn("producto", a1["mediciones"])
        self.assertEqual(a1["lecturas"]["hoja"]["visitantes"], 10)

        cuerpo = self.gh.issues[0]["body"]
        self.assertEqual(cuerpo.count("- [ ] Aprobar"), 4)        # la bloqueada no se decide
        self.assertNotIn("@alguien", cuerpo)                     # sin menciones que avisen a nadie
        pagina = (self.carpeta / "sitio" / "index.html").read_text(encoding="utf-8")
        self.assertNotIn("<script>alert", pagina)
        self.assertIn("&lt;script&gt;", pagina)
        self.assertIn("Lo que midió cada vicepresidencia", pagina)
        self.assertIn("Lo que vio cada vicepresidencia usando PriceX", pagina)
        self.assertIn("No aparece tal cual en su fuente", pagina)
        self.assertIn('id="U-', pagina)
        self.assertTrue((self.carpeta / "sitio" / "marca" / "pricex-logo.png").exists())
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

    def test_json_invalido_se_pide_de_nuevo(self):
        from mesa.llm import JSONInvalido

        class Torpe(ModeloDeEjemplo):
            def json(self, sistema, contenido):
                if "Eres la VP de Producto " in sistema and "no era JSON" not in contenido:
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
        sitio = actas.construir_sitio(self.carpeta, leer(self.carpeta / "producto" / "pricex.md"), {}, "https://x")
        self.assertIn("Todavía no hay actas", (sitio / "index.html").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
