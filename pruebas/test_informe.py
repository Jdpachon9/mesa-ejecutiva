"""Pruebas del informe diario sin internet: feeds, modelo y servidor de correo de mentira."""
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

from mesa import apa, config, documento, edicion, informe_diario, noticias, redaccion, sitio
from mesa.fuentes import VICEPRESIDENCIAS
from mesa.llm import ErrorDelModelo
from mesa.texto import cifras_sin_respaldo, sin_rastreo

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
            return b"<html><body><p>Texto del articulo.</p></body></html>", "text/html"
        return feed(url, largo=self.largo), "application/rss+xml"


class Modelo:
    """Escoge las dos primeras candidatas y las resume con cifras que sí están en la noticia."""

    def __init__(self, inventar=False, fallar=False, largo=1):
        self.inventar, self.fallar, self.largo, self.uso = inventar, fallar, largo, {"consultas": 0}

    def json(self, sistema, contenido):
        self.uso["consultas"] += 1
        if self.fallar:
            raise ErrorDelModelo("Gemini no respondió (prueba)")
        datos = json.loads(contenido.split("\n\nTu respuesta anterior")[0])
        if "editor" in sistema:
            return {"esencial": [{"id": d["id"], "frase": "Las empresas ya pueden reducir en 30 % sus tiempos"}
                                 for d in datos[:3]]}
        cifra = "75 %" if self.inventar else "30 %"
        relleno = " Esto obliga a revisar presupuestos y prioridades del área." * self.largo
        return {"seleccion": [{"id": d["id"], "titular": "Un agente de IA llega a clientes corporativos",
                               "hecho": f"La compañía anunció un agente que reduce en {cifra} el tiempo de "
                                        f"atención, con una inversión de US$ 1,5 mil millones.",
                               "implicacion": "Las áreas de servicio pueden medir el ahorro antes de escalar." + relleno}
                              for d in datos[:2]]}


class Smtp:
    enviados = []

    def __init__(self, servidor, puerto, context=None, timeout=None):
        pass

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def login(self, usuario, clave):
        self.usuario = usuario

    def send_message(self, mensaje):
        Smtp.enviados.append(mensaje)


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.originales = (config.CARPETA_INFORMES, config.ARCHIVO_ESTADO, config.CARPETA_SITIO)
        config.CARPETA_INFORMES = self.tmp / "informes"
        config.ARCHIVO_ESTADO = self.tmp / "estado" / "publicadas.json"
        config.CARPETA_SITIO = self.tmp / "sitio"
        Smtp.enviados = []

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

    def test_cifras(self):
        self.assertEqual(cifras_sin_respaldo("US$ 1,5 mil millones y 30 %", "$1.5 billion, 30%"), [])
        self.assertEqual(cifras_sin_respaldo("creció 40 %", "las ventas crecieron"), [40.0])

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


class TestRedaccion(unittest.TestCase):
    def test_rechaza_ids_y_cifras_inventadas(self):
        candidatas = [{"id": "a1", "titulo": "AI tool cuts costs 20%", "texto": "The tool cuts costs by 20%."}]
        aceptadas, problemas = redaccion.revisar([
            {"id": "zz", "titular": "x", "hecho": "y", "implicacion": "z"},
            {"id": "a1", "titular": "Recorta costos", "hecho": "Recorta 45 % de los costos.", "implicacion": "Ahorro."},
        ], candidatas, 2)
        self.assertEqual(aceptadas, [])
        self.assertEqual(len(problemas), 2)
        aceptadas, _ = redaccion.revisar([{"id": "a1", "titular": "Recorta costos", "hecho": "Recorta 20 %.",
                                           "implicacion": "Ahorro."}], candidatas, 2)
        self.assertEqual(len(aceptadas), 1)


class TestInforme(Base):
    def correr(self, **kw):
        entorno = {"GMAIL_USUARIO": "mesa@example.com", "GMAIL_CLAVE_APP": "abcd efgh ijkl mnop", **kw.pop("entorno", {})}
        return informe_diario.principal(entorno=entorno, bajar=kw.pop("bajar", Bajar()),
                                        modelo=kw.pop("modelo", Modelo()), smtp=Smtp, ahora=AHORA)

    def test_flujo_completo(self):
        caida = VICEPRESIDENCIAS[1]["fuentes"][0]["url"]
        self.assertEqual(self.correr(bajar=Bajar(caidas=[caida])), 0)
        pdf = config.CARPETA_INFORMES / "2026-12-18.pdf"
        self.assertTrue(pdf.exists())
        texto = (config.CARPETA_INFORMES / "2026-12-18.md").read_text(encoding="utf-8")
        self.assertIn("## Referencias", texto)
        self.assertIn("(Pérez y van Romburgh, 2026", texto)
        self.assertIn("Lo esencial del día", texto)
        mensaje = Smtp.enviados[0]
        self.assertIn("Informe de IA para negocios", mensaje["Subject"])
        adjuntos = [p.get_filename() for p in mensaje.walk() if p.get_filename()]
        self.assertEqual(adjuntos, ["2026-12-18.pdf"])
        cuerpo = mensaje.get_body(("plain",)).get_content()
        self.assertIn("respondieron", cuerpo)
        self.assertTrue((config.CARPETA_SITIO / "index.html").exists())
        # No repite el envío el mismo día, salvo que se pida
        self.assertEqual(self.correr(), 0)
        self.assertEqual(len(Smtp.enviados), 1)
        self.assertEqual(self.correr(entorno={"MESA_REHACER": "true"}), 0)
        self.assertEqual(len(Smtp.enviados), 2)

    def test_dos_paginas_como_maximo(self):
        self.correr(bajar=Bajar(largo=4), modelo=Modelo(largo=6))
        ejecucion = json.loads((config.ARCHIVO_ESTADO.parent / "ultima_ejecucion.json").read_text())
        self.assertLessEqual(ejecucion["paginas"], 2)
        self.assertGreater(ejecucion["noticias"], 0)

    def test_cifras_inventadas_no_entran(self):
        self.correr(modelo=Modelo(inventar=True))
        texto = (config.CARPETA_INFORMES / "2026-12-18.md").read_text(encoding="utf-8")
        self.assertNotIn("75 %", texto)

    def test_si_el_modelo_falla_igual_llega_el_correo(self):
        self.assertEqual(self.correr(modelo=Modelo(fallar=True)), 0)
        cuerpo = Smtp.enviados[0].get_body(("plain",)).get_content()
        self.assertIn("el modelo no respondió", cuerpo)

    def test_sin_correo_configurado(self):
        codigo = informe_diario.principal(entorno={}, bajar=Bajar(), modelo=Modelo(), smtp=Smtp, ahora=AHORA)
        self.assertEqual(codigo, 3)
        self.assertTrue((config.CARPETA_INFORMES / "2026-12-18.pdf").exists())

    def test_no_repite_noticias_de_dias_anteriores(self):
        import re
        self.correr()
        primero = set(re.findall(r"https://medio-\S+", (config.CARPETA_INFORMES / "2026-12-18.md").read_text()))
        informe_diario.principal(entorno={"GMAIL_USUARIO": "m@e.com", "GMAIL_CLAVE_APP": "x"}, bajar=Bajar(),
                                 modelo=Modelo(), smtp=Smtp, ahora=AHORA + timedelta(days=1))
        segundo = set(re.findall(r"https://medio-\S+", (config.CARPETA_INFORMES / "2026-12-19.md").read_text()))
        self.assertTrue(primero and segundo)
        self.assertFalse(primero & segundo)


class TestEdicion(Base):
    """La edición diaria: lo que se lee del archivo es lo mismo que se publicó, y siempre hay informe."""

    def correr(self, **kw):
        return informe_diario.principal(entorno={}, bajar=kw.pop("bajar", Bajar()), modelo=kw.pop("modelo", Modelo()),
                                        smtp=Smtp, ahora=kw.pop("ahora", AHORA))

    def test_el_archivo_guarda_la_edicion_completa(self):
        armadas, original = [], edicion.pdf_del_dia
        edicion.pdf_del_dia = lambda *a, **k: armadas.append(original(*a, **k)) or armadas[-1]
        try:
            self.correr()
        finally:
            edicion.pdf_del_dia = original
        guardada = edicion.leer(config.CARPETA_INFORMES / "2026-12-18.md")
        self.assertEqual(guardada, edicion.de_informe(armadas[0][0]))
        self.assertEqual(guardada["numero"], 1)

    def test_la_pagina_tiene_cabecera_marca_de_agua_y_referencias(self):
        self.correr()
        html = edicion.pagina(edicion.leer(config.CARPETA_INFORMES / "2026-12-18.md"))
        for parte in ("<h1>Mesa ejecutiva</h1>", "Edición n.º 1", "Viernes 18 de diciembre de 2026", 'class="agua"',
                      "Resumen ejecutivo", "Implicación.", "Referencias", "18 de diciembre)."):
            self.assertTrue(parte in html, parte)

    def test_escapa_lo_que_traen_las_noticias(self):
        e = {"fecha": "2026-12-18", "numero": 1, "esencial": [], "referencias": [], "secciones": [
            {"nombre": "Área", "nota": "", "noticias": [{"titular": "<script>x</script>", "hecho": "a <b>", "cita": "(X, 2026)",
                                                         "implicacion": "c & d"}]}]}
        cuerpo = edicion.cuerpo(e)
        self.assertNotIn("<script>", cuerpo)
        self.assertIn("c &amp; d", cuerpo)

    def test_sin_navegador_sale_en_el_formato_clasico(self):
        original = edicion.navegador
        edicion.navegador = lambda: None
        try:
            self.assertEqual(self.correr(), 3)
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
