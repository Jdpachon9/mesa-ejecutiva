"""Compara versiones del encargo al editor con las noticias de una edición ya publicada."""
import json, os, sys
sys.path.insert(0, ".")
from mesa import redaccion as r
from mesa.llm import Gemini
e = json.load(open("informes/2026-12-28.json"))
noticias = [{"id": f"n{i}", "area": s["nombre"], "titular": x["titular"], "hecho": x["hecho"], "implicacion": x["implicacion"]}
            for i, (s, x) in enumerate((s, x) for s in e["secciones"] for x in s["noticias"])]
i = r.SISTEMA_EDITOR.index('- "lectura"'); j = r.SISTEMA_EDITOR.index("Responde solo con JSON")
def con(texto): return r.SISTEMA_EDITOR[:i] + texto + "\n\n" + r.SISTEMA_EDITOR[j:]
B = '''- "lectura": tu lectura del día en dos frases, de máximo 20 palabras cada una. Elige una sola idea, la más útil para \
quien dirige una empresa, y déjala clara; no intentes cubrir todas las noticias. La primera frase dice qué está \
cambiando; la segunda, qué conviene hacer. Usa palabras corrientes, sin cifras ni nombres de empresas. No empieces con \
«El», «Las noticias», «Hoy» o «Mientras». Un ejemplo del tono, sobre otro tema: «Bajar precios atrajo más clientes, \
pero no dejó más ganancia. Conviene revisar primero inventarios, devoluciones y tiempos de entrega, donde se pierde \
el margen».'''
C = '''- "lectura": el comentario con el que un editor experimentado abre la edición: dos frases, de máximo 20 palabras cada \
una, sobre una sola idea que se desprenda de las noticias esenciales. La primera señala un contraste o un cambio que un \
lector atento podría pasar por alto; la segunda dice qué conviene hacer. Escribe como se habla en una junta directiva: \
sujeto concreto, verbo simple y nada de abstracciones, como «brechas», «gestión», «procesos operativos» o «adopción». \
Sin cifras ni nombres de empresas. Un ejemplo, sobre otro tema: «Bajar precios atrajo más clientes, pero no dejó más \
ganancia. Antes de repetir la oferta, conviene saber cuánto cuestan las devoluciones».'''
m = Gemini(os.environ["GEMINI_API_KEY"])
for nombre, sistema, piensa in (("A", r.SISTEMA_EDITOR, "medium"), ("B", con(B), "medium"), ("B alto", con(B), "high"), ("C", con(C), "medium"), ("C alto", con(C), "high"), ("C alto 2", con(C), "high")):
    d = m.json(sistema.format(n=3, estilo=r.ESTILO, seguridad=r.SEGURIDAD), json.dumps(noticias, ensure_ascii=False), piensa)
    print("RESULTADO", nombre, "|", d.get("lectura"), "|", " // ".join(f["frase"] for f in d.get("esencial", [])))
print("RESULTADO uso", m.uso)
