"""La conexión con Gemini. La clave llega por la variable GEMINI_API_KEY (un secreto de GitHub), nunca en el código.

Dos tipos de consulta, siempre por separado:
- json(): la propuesta o la revisión, en JSON. El código la valida antes de usarla.
- investigar(): solo si MESA_BUSQUEDA=gemini. Usa la búsqueda de Google dentro de Gemini, que en el nivel gratis no
  está disponible; con facturación activa trae 5.000 búsquedas gratis al mes.
"""
import json
import re
import time

from . import config


class ErrorDelModelo(RuntimeError):
    pass


class JSONInvalido(ErrorDelModelo):
    """El modelo respondió, pero no con JSON: se le pide de nuevo."""


def _pasajero(error):
    texto = str(error)
    return any(s in texto for s in ("429", "RESOURCE_EXHAUSTED", "500", "503", "UNAVAILABLE", "INTERNAL", "timed out"))


def leer_json(texto):
    """El JSON de la respuesta. Si el modelo lo envolvió en texto o en ```, se toma el primer bloque completo."""
    texto = (texto or "").strip()
    try:
        return json.loads(texto)
    except json.JSONDecodeError:
        pass
    bloque = re.search(r"(\{.*\}|\[.*\])", texto, re.S)
    if bloque:
        try:
            return json.loads(bloque.group(1))
        except json.JSONDecodeError:
            pass
    raise JSONInvalido("la respuesta no era JSON válido")


class Gemini:
    def __init__(self, clave, modelo=config.MODELO):
        from google import genai
        self.cliente = genai.Client(api_key=clave)
        self.modelo = modelo
        self.uso = {"consultas": 0, "tokens_entrada": 0, "tokens_salida": 0, "segundos": 0.0, "busquedas": 0}
        self._ultima = 0.0

    def _consultar(self, contenido, **ajustes):
        from google.genai import types
        espera = config.PAUSA_ENTRE_CONSULTAS - (time.time() - self._ultima)
        if espera > 0:
            time.sleep(espera)
        ultimo_error = None
        for intento in range(config.INTENTOS):
            inicio = time.time()
            try:
                respuesta = self.cliente.models.generate_content(
                    model=self.modelo, contents=contenido, config=types.GenerateContentConfig(**ajustes))
            except Exception as error:
                ultimo_error = error
                if not _pasajero(error) or intento == config.INTENTOS - 1:
                    break
                time.sleep(15 * (intento + 1))
                continue
            finally:
                self._ultima = time.time()
            uso = getattr(respuesta, "usage_metadata", None)
            self.uso["consultas"] += 1
            self.uso["tokens_entrada"] += getattr(uso, "prompt_token_count", None) or 0
            self.uso["tokens_salida"] += ((getattr(uso, "candidates_token_count", None) or 0)
                                          + (getattr(uso, "thoughts_token_count", None) or 0))
            self.uso["segundos"] += time.time() - inicio
            return respuesta
        raise ErrorDelModelo(f"Gemini no respondió ({type(ultimo_error).__name__}: {str(ultimo_error)[:120]})")

    def json(self, sistema, contenido):
        # Sin cambiar la temperatura: en los modelos Gemini 3 Google recomienda dejarla en su valor por defecto
        respuesta = self._consultar(contenido, system_instruction=sistema, response_mime_type="application/json")
        return leer_json(respuesta.text)

    def investigar(self, consulta):
        """(resumen, fuentes) con la búsqueda de Google. Las fuentes salen de los metadatos, no del texto."""
        from google.genai import types
        respuesta = self._consultar(consulta, tools=[types.Tool(google_search=types.GoogleSearch())])
        self.uso["busquedas"] += 1
        fuentes, vistos = [], set()
        candidato = (getattr(respuesta, "candidates", None) or [None])[0]
        meta = getattr(candidato, "grounding_metadata", None)
        for trozo in (getattr(meta, "grounding_chunks", None) or []):
            web = getattr(trozo, "web", None)
            enlace, titulo = getattr(web, "uri", None), getattr(web, "title", None)
            if enlace and enlace.startswith("https://") and enlace not in vistos:
                vistos.add(enlace)
                fuentes.append({"titulo": titulo or enlace, "medio": titulo or "Búsqueda de Google",
                                "fecha": "", "enlace": enlace, "idioma": ""})
        return (respuesta.text or "").strip(), fuentes


def costo(uso):
    usd = (uso["tokens_entrada"] * config.PRECIO_ENTRADA_USD + uso["tokens_salida"] * config.PRECIO_SALIDA_USD) / 1e6
    return {**uso, "segundos": round(uso["segundos"], 1), "usd": round(usd, 5),
            "pesos": round(usd * config.DOLAR_EN_PESOS)}
