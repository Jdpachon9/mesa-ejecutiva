"""Pruebas del informe diario sin internet: feeds, artículos y modelo de mentira."""
import hashlib
import json
import shutil
import tempfile
import unittest
import urllib.error
from datetime import datetime, timedelta, timezone
from email.utils import format_datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from mesa import apa, config, documento, edicion, informe_diario, noticias, redaccion, sitio, turno
from mesa.fuentes import VICEPRESIDENCIAS
from mesa.llm import ErrorDelModelo
from mesa.texto import cifras_sin_respaldo, porcentajes_en_cifras, sin_rastreo

AHORA = datetime(2026, 12, 18, 5, 45, tzinfo=ZoneInfo("America/Bogota"))


def feed(url, cantidad=4, horas=3, largo=1):
    """Un RSS con noticias de IA recientes, distintas para cada fuente."""
    base = hashlib.sha1(url.encode()).hexdigest()[:6]
    empresas = ["Acme", "Globex", "Initech", "Umbrella", "Hooli", "Stark", "Wayne", "Wonka", "Tyrell", "Cyberdyne",
                "Soylent", "Vandelay", "Pied", "Oscorp", "Massive", "Aperture"]
    acciones = ["launches", "acquires", "prices", "expands", "pilots", "regulates", "funds", "audits", "automates",
                "cuts", "doubles", "licenses"]
    objetos = ["copilot", "assistant", "chatbot", "platform", "agents", "analytics", "forecasting", "search",
               "underwriting", "routing", "procurement", "hiring"]
    items = []
    for i in range(cantidad):
        h = int(hashlib.sha1(f"{url}{i}".encode()).hexdigest(), 16)
        titulo = (f"{empresas[h % 16]} {acciones[(h // 16) % 12]} AI {objetos[(h // 192) % 12]} "
                  f"{empresas[(h // 2304) % 16]}-{base}-{i}")
        fecha = format_datetime((AHORA - timedelta(hours=horas + i)).astimezone(timezone.utc))
        texto = (f"La empresa {base} anunció un agente de inteligencia artificial para empresas que reduce en 30 % "
                 f"el tiempo de atención y costará $1.5 billion en inversión. ") * largo
        items.append(f"""<item><title>{titulo}</title>
<link>https://medio-{base}.example.com/nota-{i}</link><pubDate>{fecha}</pubDate>
<dc:creator>Ana María Pérez and Marlize van Romburgh</dc:creator>
<description><![CDATA[<p>{texto}</p>]]></description></item>""")
    return (f"""<?xml version="1.0"?><rss version="2.0" xmlns:dc="http://purl.org/dc/elements/1.1/"><channel>
<title>Medio {base}</title><link>https://medio-{base}.example.com</link>{''.join(items)}</channel></rss>""").encode()


class Bajar:
    def __init__(self, caidas=(), largo=1):
        self.caidas, self.largo = set(caidas), largo

    def __call__(self, url, tiempo=None):
        if url.endswith("/robots.txt"):
            raise urllib.error.HTTPError(url, 404, "no hay", {}, None)
        if url in self.caidas:
            raise urllib.error.URLError("caída")
        if "example.com/nota" in url:
            texto = ("La empresa anunció un agente de inteligencia artificial que reduce en 30 % el tiempo de atención "
                     "y costará $1.5 billion en inversión. Ya funciona en tres bancos y atiende 4.200 casos al mes. ")
            return f"<html><body><article><p>{texto * 6}</p></article></body></html>".encode(), "text/html"
        return feed(url, largo=self.largo), "application/rss+xml"


class Modelo:
    """Escoge las dos primeras candidatas y las redacta con cifras que sí están en la noticia."""

    def __init__(self, inventar=False, fallar=False, largo=1, saturado=None):
        self.inventar, self.fallar, self.largo, self.uso, self.pasos = inventar, fallar, largo, {"consultas": 0}, []
        self.saturado = dict(saturado or {})      # {vicepresidencia: consultas seguidas que fallan}

    def json(self, sistema, contenido, razonamiento="minimal"):
        self.uso["consultas"] += 1
        if self.fallar:
            raise ErrorDelModelo("Gemini no respondió (prueba)")
        for nombre, veces in self.saturado.items():
            if veces and nombre in sistema and '"noticias"' in sistema:
                self.saturado[nombre] -= 1
                raise ErrorDelModelo("Gemini no respondió (503)")
        datos = json.loads(contenido.split("\n\nTu respuesta anterior")[0])
        cifra = "75 %" if self.inventar else "30 %"
        hecho = f"La compañía anunció un agente que reduce en {cifra} el tiempo de atención, con US$ 1,5 mil millones."
        if '"seleccion"' in sistema:
            self.pasos.append("escoger")
            return {"seleccion": [d["id"] for d in datos[:2]]}
        if '"noticias"' in sistema:
            self.pasos.append("redactar")
            relleno = " Las áreas pueden medir el ahorro de la operación y comparar proveedores antes de decidir." * self.largo
            return {"noticias": [{"id": d["id"], "titular": "Un agente de IA llega a clientes corporativos",
                                  "hecho": hecho + relleno, "implicacion": "Conviene medir el ahorro antes de escalar.",
                                  "cifra": {"valor": cifra, "que": "menos tiempo de atención con el agente"}}
                                 for d in datos]}
        if '"lectura"' in sistema:
            self.pasos.append("editar")
            return {"esencial": [{"id": d["id"], "frase": "Las empresas ya pueden reducir en 30 % sus tiempos"}
                                 for d in datos[2:5]],
                    "lectura": "Las noticias de hoy muestran que la discusión pasó de probar la tecnología a medir lo "
                               "que devuelve, y que gana quien ya tiene ordenados sus procesos y sus datos."}
        self.pasos.append("desarrollar")
        return {"hecho": hecho + " El agente ya funciona en tres bancos.", "implicacion": "Conviene pedir una prueba con datos propios.",
                "claves": ["Atiende 4.200 casos al mes.", "Funciona en tres bancos", "Requiere una persona que apruebe"]}


class TestLectura(unittest.TestCase):
    """Una noticia de la que solo se tiene el resumen cortado cede su lugar y no abre la edición."""
    def test_las_completas_van_primero(self):
        largos = {"a": 40, "b": 300, "c": 30, "d": 200}
        leer = lambda ids, n: [x["id"] for x in noticias.leer_escogidas(
            [{"id": i, "enlace": i, "texto": "palabra " * largos[i]} for i in ids], n, type("R", (), {"permite": lambda s, u: False})())]
        self.assertEqual(leer("abcd", 2), ["b", "d"])
        self.assertEqual(leer("abc", 2), ["a", "b"])
        self.assertEqual(leer("ac", 2), ["a", "c"])

    def test_no_abre_con_una_noticia_cortada(self):
        x = lambda i, n: {"id": i, "vp": "Área", "titulo": "Título 30 %", "titular": "Titular", "medio": "Medio", "hecho": "Hecho 30 %.",
                          "implicacion": "Nota.", "texto": "texto 30 % " * n, "cita": ""}
        secciones = [{"noticias": [x(str(i), 20 if i == 2 else 120)]} for i in range(5)]
        apertura = informe_diario.abrir_edicion(Modelo(), secciones)
        self.assertEqual([f["id"] for f in apertura["esencial"]], ["3", "2", "4"])


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.originales = (config.CARPETA_INFORMES, config.ARCHIVO_ESTADO, config.CARPETA_SITIO)
        config.CARPETA_INFORMES = self.tmp / "informes"
        config.ARCHIVO_ESTADO = self.tmp / "estado" / "publicadas.json"
        config.CARPETA_SITIO = self.tmp / "sitio"

    def tearDown(self):
        config.CARPETA_INFORMES, config.ARCHIVO_ESTADO, config.CARPETA_SITIO = self.originales
        shutil.rmtree(self.tmp, ignore_errors=True)


class TestTexto(unittest.TestCase):
    def test_filtro_de_ia(self):
        self.assertTrue(noticias.es_de_ia("OpenAI lanza un modelo para empresas"))
        self.assertTrue(noticias.es_de_ia("Los bancos aceleran la IA generativa"))
        self.assertTrue(noticias.es_de_ia("Marketers test AI agents"))
        self.assertFalse(noticias.es_de_ia("La empresa llama a junta de accionistas"))
        self.assertFalse(noticias.es_de_ia("Tasas de interés suben en diciembre"))
        self.assertTrue(noticias.trata_de_ia("Los bancos usan IA para cobrar", ""))
        self.assertFalse(noticias.trata_de_ia("Sube el precio de la papa", "La cosecha cayó. " * 40 + "Hay inteligencia artificial."))

    def test_cifras(self):
        self.assertEqual(cifras_sin_respaldo("US$ 1,5 mil millones y 30 %", "$1.5 billion, 30%"), [])
        self.assertEqual(cifras_sin_respaldo("creció 40 %", "las ventas crecieron"), [40.0])
        self.assertEqual(cifras_sin_respaldo("en 3 plantas", "it runs in three plants"), [])

    def test_plazos(self):
        fuente = "The bank built it in less than five months. A 14-day forecast, 12 months of data and a year-long pilot, two years later."
        for resumen in ("en menos de cinco meses", "pronósticos de catorce días", "con un año de datos", "dos años después",
                        "durante el primer mes", "crece al año", "en los últimos años", "cada día", "pasó de días a horas"):
            self.assertEqual(cifras_sin_respaldo(resumen, fuente), [], resumen)
        self.assertEqual(cifras_sin_respaldo("en menos de un mes", fuente), ["«un mes»"])
        self.assertEqual(cifras_sin_respaldo("tras treinta y cinco semanas", fuente), ["«treinta y cinco semanas»"])

    def test_porcentajes_en_cifras(self):
        for letras, cifras in (("cayó cincuenta y dos por ciento", "cayó 52 %"), ("el diez por ciento", "el 10 %"),
                               ("entre veinte y treinta por ciento", "entre veinte y 30 %"), ("un 45 por ciento", "un 45 %"),
                               ("sube 3,5% al año", "sube 3,5 % al año"), ("dieciséis por ciento", "16 %"),
                               ("una parte por ciento", "una parte por ciento")):
            self.assertEqual(porcentajes_en_cifras(letras), cifras)

    def test_el_titulo_no_lleva_usuarios_de_redes(self):
        quitar = lambda t: noticias.SIN_USUARIOS.sub("", t)
        self.assertEqual(quitar("Google changes search via @sejournal, @martinibuster"), "Google changes search")
        self.assertEqual(quitar("Pagos via Bre-B crecen"), "Pagos via Bre-B crecen")

    def test_los_usuarios_genericos_no_firman(self):
        firma = lambda *n: noticias._autores({"authors": [{"name": x} for x in n]})
        self.assertEqual(firma("admin"), [])
        self.assertEqual(firma("Staff Writer", "Ana Pérez"), ["Ana Pérez"])

    def test_enlaces_sin_rastreo(self):
        self.assertEqual(sin_rastreo("https://a.co/n/?utm_source=rss&utm_medium=feed"), "https://a.co/n/")
        self.assertEqual(sin_rastreo("https://a.co/n?id=7&utm_source=rss#parte"), "https://a.co/n?id=7#parte")
        self.assertEqual(sin_rastreo("https://a.co/n"), "https://a.co/n")


class TestApa(unittest.TestCase):
    def test_nombres(self):
        self.assertEqual(apa.autor_referencia("Andrew Hutchinson"), "Hutchinson, A.")
        self.assertEqual(apa.autor_referencia("Marlize van Romburgh"), "van Romburgh, M.")
        self.assertEqual(apa.autor_referencia("Jean-Pierre Dupont"), "Dupont, J.-P.")
        self.assertEqual(apa.autor_referencia("OpenAI"), "OpenAI")
        self.assertEqual(apa.lista_autores(["Ana Pérez", "Luis Gómez", "Eva Ruiz"]), "Pérez, A., Gómez, L. y Ruiz, E.")

    def test_referencias_y_citas(self):
        fecha = datetime(2026, 12, 17, tzinfo=timezone.utc)
        entradas = [
            {"id": "1", "autores": ["Andrew Hutchinson"], "medio": "Marketing Dive", "titulo": "Zeta", "fecha": fecha,
             "enlace": "https://a.co/1"},
            {"id": "2", "autores": ["Andrew Hutchinson"], "medio": "Marketing Dive", "titulo": "Alfa", "fecha": fecha,
             "enlace": "https://a.co/2"},
            {"id": "3", "autores": [], "medio": "OpenAI", "titulo": "Nuevo modelo", "fecha": fecha,
             "enlace": "https://openai.com/x"},
            {"id": "4", "autores": ["Ana Pérez", "Luis Gómez", "Eva Ruiz"], "medio": "CFO Dive", "titulo": "Costos",
             "fecha": fecha, "enlace": "https://c.co/4"},
        ]
        refs = apa.construir(entradas)
        self.assertEqual(entradas[1]["cita"], "(Hutchinson, 2026a)")
        self.assertEqual(entradas[0]["cita"], "(Hutchinson, 2026b)")
        self.assertEqual(entradas[2]["cita"], "(OpenAI, 2026)")
        self.assertEqual(entradas[3]["cita"], "(Pérez et al., 2026)")
        self.assertEqual([r["id"] for r in refs], ["2", "1", "3", "4"])
        openai = next(r for r in refs if r["id"] == "3")
        self.assertEqual((openai["autor"], openai["fecha"], openai["sitio"]), ("OpenAI.", "(2026, 17 de diciembre).", ""))
        self.assertEqual(refs[0]["fecha"], "(2026a, 17 de diciembre).")
        pregunta = apa.construir([{**entradas[2], "titulo": "¿Sirve la IA?"}])[0]
        self.assertEqual((pregunta["titulo"], openai["titulo"]), ("¿Sirve la IA?", "Nuevo modelo."))


class TestRedaccion(unittest.TestCase):
    NOTICIA = {"id": "a1", "titulo": "AI tool cuts costs 20%", "texto": "The tool cuts costs by 20%."}
    NOTA = {"id": "a1", "titular": "Recorta costos", "hecho": "La herramienta recorta 20 % de los costos.",
            "implicacion": "Conviene medir el ahorro antes de escalar."}

    def test_rechaza_ids_y_cifras_inventadas(self):
        aceptadas, problemas = redaccion.revisar(
            [{**self.NOTA, "id": "zz"}, {**self.NOTA, "hecho": "Recorta 45 % de los costos."}], [self.NOTICIA])
        self.assertEqual(aceptadas, [])
        self.assertEqual(len(problemas), 2)
        self.assertEqual(len(redaccion.revisar([self.NOTA], [self.NOTICIA])[0]), 1)

    def test_rechaza_lo_que_no_esta_en_espanol(self):
        nota = {**self.NOTA, "hecho": "The company cuts costs by 20% with a new tool for customer service teams."}
        self.assertEqual(redaccion.revisar([nota], [self.NOTICIA])[0], [])

    def test_la_cifra_del_dia_tambien_se_verifica(self):
        nota = lambda valor: redaccion.revisar([{**self.NOTA, "cifra": {"valor": valor, "que": "de ahorro en costos"}}],
                                               [self.NOTICIA])[0][0]["cifra"]
        self.assertEqual(nota("20 %"), {"valor": "20 %", "que": "de ahorro en costos"})
        self.assertIsNone(nota("2027"))
        matiz = lambda hecho: redaccion._cifra({"valor": "10 %", "que": "de los usuarios"}, "less than 10% of users", hecho)["valor"]
        self.assertEqual((matiz("Afectó a menos del 10 % de los usuarios."), matiz("Afectó al 10 %.")), ("menos del 10 %", "10 %"))
        self.assertIn("<b><span>Menos del</span> 10", edicion._cifra({"valor": "menos del 10 %", "que": "x", "cita": "(A, 2026)"}))
        self.assertIn("<b>US$", edicion._cifra({"valor": "US$ 14.000 millones", "que": "x", "cita": "(A, 2026)"}))
        self.assertIsNone(nota("35 %"))
        self.assertIsNone(nota("una parte"))


class TestInforme(Base):
    def correr(self, **kw):
        return informe_diario.principal(entorno=kw.pop("entorno", {}), bajar=kw.pop("bajar", Bajar()), modelo=kw.pop(
            "modelo", Modelo()), ahora=kw.pop("ahora", AHORA), esperar=self.esperas.append)

    def setUp(self):
        super().setUp()
        self.esperas = []

    def test_la_edicion_cierra_la_noche_anterior(self):
        turnos = lambda evento, h: turno.decidir(evento, AHORA.replace(hour=h, minute=59))
        self.assertEqual([turnos("schedule", h)["fecha"] for h in (5, 17, 18, 23)],
                         ["2026-12-18", "2026-12-18", "2026-12-19", "2026-12-19"])
        self.assertEqual(turnos("workflow_dispatch", 20), {"fecha": "2026-12-18", "trabajar": "si", "rehacer": ""})
        self.correr(entorno={"MESA_FECHA": "2026-12-19"}, ahora=AHORA.replace(hour=20))
        self.assertTrue((config.CARPETA_INFORMES / "2026-12-19.pdf").exists())
        self.assertFalse((config.CARPETA_INFORMES / "2026-12-18.pdf").exists())
        self.assertEqual((turnos("schedule", 17)["trabajar"], turnos("schedule", 21)["trabajar"]), ("si", "no"))

    def test_vuelve_a_las_secciones_que_quedaron_sin_redactar(self):
        areas = [vp["nombre"] for vp in VICEPRESIDENCIAS]
        self.correr(modelo=Modelo(saturado={areas[1]: 1, areas[3]: 2}))
        self.assertEqual(self.esperas, list(config.VUELTAS_EXTRA))
        self.assertTrue(all(x["noticias"] for x in self.leer()["secciones"]))
        self.assertEqual(turno.pendientes(AHORA.date()), [])

    def test_una_seccion_pendiente_se_completa_antes_de_que_empiece_el_dia(self):
        area, noche = VICEPRESIDENCIAS[1]["nombre"], AHORA.replace(hour=21)
        self.correr(modelo=Modelo(saturado={area: 99}), entorno={"MESA_FECHA": "2026-12-19"}, ahora=noche)
        vacia = [x for x in self.leer("2026-12-19")["secciones"] if not x["noticias"]]
        self.assertEqual([(x["nombre"], x["nota"]) for x in vacia], [(area, "Esta sección no tiene notas en la edición de hoy.")])
        self.assertEqual(turno.decidir("schedule", noche), {"fecha": "2026-12-19", "trabajar": "si", "rehacer": "true"})
        manana = AHORA + timedelta(days=1)
        self.assertEqual(turno.decidir("schedule", manana)["trabajar"], "si")
        self.assertEqual(turno.decidir("schedule", manana.replace(hour=9))["trabajar"], "no")

    def leer(self, dia="2026-12-18"):
        return edicion.leer(config.CARPETA_INFORMES / f"{dia}.md")

    def test_flujo_completo(self):
        caida, modelo = VICEPRESIDENCIAS[1]["fuentes"][0]["url"], Modelo()
        self.assertEqual(self.correr(bajar=Bajar(caidas=[caida]), modelo=modelo), 0)
        self.assertTrue((config.CARPETA_INFORMES / "2026-12-18.pdf").exists())
        self.assertEqual(modelo.pasos, ["escoger", "redactar"] * len(VICEPRESIDENCIAS) + ["editar", "desarrollar"])
        texto = (config.CARPETA_INFORMES / "2026-12-18.md").read_text(encoding="utf-8")
        for parte in ("## Resumen ejecutivo", "## Cifras del día", "## Referencias", "(Pérez y van Romburgh, 2026"):
            self.assertIn(parte, texto)
        self.assertEqual(sum(len(s["noticias"]) for s in self.leer()["secciones"]), sum(vp["noticias"] for vp in VICEPRESIDENCIAS))
        # No redacta dos veces el mismo día, salvo que se pida
        segundo = Modelo()
        self.assertEqual(self.correr(modelo=segundo), 0)
        self.assertEqual(segundo.pasos, [])
        self.assertEqual(self.correr(modelo=segundo, entorno={"MESA_REHACER": "true"}), 0)
        self.assertGreater(len(segundo.pasos), 0)

    def test_tres_paginas_como_maximo(self):
        self.correr(modelo=Modelo(largo=9))
        ejecucion = json.loads((config.ARCHIVO_ESTADO.parent / "ultima_ejecucion.json").read_text())
        self.assertLessEqual(ejecucion["paginas"], 3)
        self.assertGreater(ejecucion["noticias"], len(VICEPRESIDENCIAS) - 1)

    def test_cifras_inventadas_no_entran(self):
        self.correr(modelo=Modelo(inventar=True))
        self.assertFalse((config.CARPETA_INFORMES / "2026-12-18.pdf").exists())

    def test_sin_redaccion_en_espanol_no_se_publica(self):
        self.correr()
        for modelo in (Modelo(fallar=True), None):
            self.assertEqual(self.correr(modelo=modelo, ahora=AHORA + timedelta(days=1)), 0)
            self.assertFalse((config.CARPETA_INFORMES / "2026-12-19.pdf").exists())
            self.assertIn("viernes 18", (config.CARPETA_SITIO / "index.html").read_text(encoding="utf-8").lower())

    def test_no_repite_noticias_de_dias_anteriores(self):
        self.correr()
        self.correr(ahora=AHORA + timedelta(days=1))
        primero, segundo = ({r["url"] for r in self.leer(d)["referencias"]} for d in ("2026-12-18", "2026-12-19"))
        self.assertTrue(primero and segundo)
        self.assertFalse(primero & segundo)


class TestEdicion(Base):
    """La edición diaria: lo que se lee del archivo es lo mismo que se publicó, y siempre hay informe."""

    def correr(self, **kw):
        return informe_diario.principal(entorno={}, bajar=kw.pop("bajar", Bajar()), modelo=kw.pop("modelo", Modelo()),
                                        ahora=kw.pop("ahora", AHORA))

    def test_el_archivo_guarda_la_edicion_completa(self):
        armadas, original = [], edicion.pdf_del_dia
        edicion.pdf_del_dia = lambda *a, **k: armadas.append(original(*a, **k)) or armadas[-1]
        try:
            self.correr()
        finally:
            edicion.pdf_del_dia = original
        guardada = edicion.leer(config.CARPETA_INFORMES / "2026-12-18.md")
        self.assertEqual(guardada, edicion.de_informe(armadas[0][0]))
        self.assertEqual((guardada["numero"], len(guardada["cifras"])), (1, config.CIFRAS_DEL_DIA))
        abre = edicion.principal(guardada)[1]
        self.assertEqual(len(abre["claves"]), 3)

    def test_las_primeras_ediciones_se_leen_del_markdown(self):
        self.correr()
        (config.CARPETA_INFORMES / "2026-12-18.json").unlink()
        e = edicion.leer(config.CARPETA_INFORMES / "2026-12-18.md")
        self.assertEqual(len(e["secciones"]), len(VICEPRESIDENCIAS))
        self.assertTrue(e["referencias"] and all(x["hecho"] and x["cita"] for s in e["secciones"] for x in s["noticias"]))

    def test_la_pagina_tiene_cabecera_marca_de_agua_y_referencias(self):
        self.correr()
        html = edicion.pagina(edicion.leer(config.CARPETA_INFORMES / "2026-12-18.md"))
        for parte in ("<h1>Mesa ejecutiva</h1>", "Edición n.º 1", "Viernes 18 de diciembre de 2026", 'class="agua"',
                      "Resumen ejecutivo", "Cifras del día", "Implicación.", "Referencias", "18 de diciembre)."):
            self.assertTrue(parte in html, parte)

    def test_escapa_lo_que_traen_las_noticias(self):
        e = {"fecha": "2026-12-18", "numero": 1, "lectura": "", "esencial": [], "referencias": [],
             "cifras": [{"valor": "<b>5 %", "que": "x", "cita": "(X, 2026)"}], "secciones": [
                 {"nombre": "Área", "nota": "", "noticias": [{"titular": "<script>x</script>", "hecho": "a <b>", "claves": [],
                                                              "cita": "(X, 2026)", "implicacion": "c & d"}]}]}
        cuerpo = edicion.primera_pagina(e) + edicion.cuerpo(e)
        self.assertNotIn("<script>", cuerpo)
        self.assertIn("c &amp; d", cuerpo)
        self.assertIn("&lt;b&gt;5", cuerpo)

    def test_sin_navegador_sale_en_el_formato_sencillo(self):
        original = edicion.navegador
        edicion.navegador = lambda: None
        try:
            self.assertEqual(self.correr(), 0)
        finally:
            edicion.navegador = original
        self.assertTrue((config.CARPETA_INFORMES / "2026-12-18.pdf").exists())

    def test_la_pagina_publica_y_sus_datos(self):
        self.correr()
        self.correr(ahora=AHORA + timedelta(days=1))
        base = config.CARPETA_SITIO
        self.assertEqual(sitio.construir(), 2)
        fichas = json.loads((base / "ediciones.json").read_text(encoding="utf-8"))
        self.assertEqual([(f["fecha"], f["numero"]) for f in fichas], [("2026-12-19", 2), ("2026-12-18", 1)])
        self.assertEqual(len(fichas[0]["areas"]), len(VICEPRESIDENCIAS))
        for f in fichas:
            for clave in ("pagina", "pdf", "portada", "miniatura"):
                self.assertTrue((base / f[clave]).exists(), f[clave])
        self.assertEqual(len(json.loads((base / "archivo.json").read_text(encoding="utf-8"))), 2)
        self.assertIn("Edición n.º 2", (base / "index.html").read_text(encoding="utf-8"))
        self.assertTrue((base / "compartir.jpg").exists())


if __name__ == "__main__":
    unittest.main()
