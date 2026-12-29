"""La conexión con Gemini. La clave llega por la variable GEMINI_API_KEY (un secreto de GitHub), nunca en el código.
Todas las respuestas se piden en JSON y el código las valida antes de usarlas. Si el modelo principal está saturado,
espera e insiste, y se turna con uno suplente."""
import json
import re
import time

from . import config

PRECIO_ENTRADA_USD = 0.30     # Gemini 3.5 Flash-Lite, por millón de tokens, a precio de lista
PRECIO_SALIDA_USD = 2.50


class ErrorDelModelo(RuntimeError):
    pass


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
    raise ErrorDelModelo("la respuesta no era JSON válido")


class Gemini:
    def __init__(self, clave, modelo=config.MODELO):
        from google import genai
        self.cliente = genai.Client(api_key=clave)
        self.modelo, self.suplente = modelo, config.MODELO_SUPLENTE
        self.paciencia = config.ESPERA_TOTAL
        self.uso = {"consultas": 0, "tokens_entrada": 0, "tokens_salida": 0}
        self._ultima = 0.0
        self.razona = True

    def json(self, sistema, contenido, razonamiento="minimal"):
        """`razonamiento` es cuánto piensa el modelo antes de responder: poco para escoger, más para redactar."""
        from google.genai import types
        ajustes = {"system_instruction": sistema, "response_mime_type": "application/json"}
        if self.razona:
            ajustes["thinking_config"] = {"thinking_level": razonamiento}
        espera = config.PAUSA_ENTRE_CONSULTAS - (time.time() - self._ultima)
        if espera > 0:
            time.sleep(espera)
        ultimo_error = None
        ultimo = len(config.ESPERAS)
        for intento in range(ultimo + 1):
            modelo = self.suplente if intento % 2 and self.suplente else self.modelo     # se turnan si hay saturación
            try:
                respuesta = self.cliente.models.generate_content(
                    model=modelo, contents=contenido, config=types.GenerateContentConfig(**ajustes))
            except Exception as error:
                ultimo_error = error
                if modelo != self.modelo and not _pasajero(error):      # el suplente no sirve para esta clave
                    self.suplente = None
                    continue
                if "thinking" in str(error).lower() and self.razona:      # un modelo que no admite este ajuste
                    self.razona = ajustes.pop("thinking_config") and False
                    continue
                if not _pasajero(error) or intento == ultimo:
                    break
                espera = min(config.ESPERAS[intento], self.paciencia)
                self.paciencia -= espera
                time.sleep(espera)
                continue
            finally:
                self._ultima = time.time()
            uso = getattr(respuesta, "usage_metadata", None)
            self.uso["consultas"] += 1
            self.uso["tokens_entrada"] += getattr(uso, "prompt_token_count", None) or 0
            self.uso["tokens_salida"] += ((getattr(uso, "candidates_token_count", None) or 0)
                                          + (getattr(uso, "thoughts_token_count", None) or 0))
            return leer_json(respuesta.text)
        raise ErrorDelModelo(f"Gemini no respondió ({type(ultimo_error).__name__}: {str(ultimo_error)[:120]})")


def costo_usd(uso):
    return round((uso.get("tokens_entrada", 0) * PRECIO_ENTRADA_USD
                  + uso.get("tokens_salida", 0) * PRECIO_SALIDA_USD) / 1e6, 5)
