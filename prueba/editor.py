"""Qué modelos hay disponibles para esta clave y cuáles responden ahora (prueba temporal)."""
import json, os, time
from google import genai
from google.genai import types
c = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
nombres = [m.name.replace("models/", "") for m in c.models.list() if "generateContent" in (m.supported_actions or [])]
print("DISPONIBLES", [n for n in nombres if "gemini" in n and not any(x in n for x in ("tts", "image", "audio", "live", "embedding", "robotics", "computer"))])
print("CONFIGURADO", os.environ.get("MESA_MODELO") or "(el del código)")
for m in ("gemini-3.5-flash-lite", "gemini-3.5-flash", "gemini-3.1-flash-lite", "gemini-3-flash-preview", "gemini-2.5-flash", "gemini-2.5-flash-lite"):
    for razona in ("medium",):
        t = time.time()
        try:
            r = c.models.generate_content(model=m, contents="Resume en una frase, en español: «Morgan Stanley uses an AI agent to investigate 18,000 reconciliation breaks»",
                config=types.GenerateContentConfig(system_instruction='Responde solo con JSON: {"frase": "..."}', response_mime_type="application/json", thinking_config={"thinking_level": razona}))
            print("RESPONDE", m, razona, round(time.time() - t, 1), "s", json.loads(r.text), r.usage_metadata.candidates_token_count, r.usage_metadata.thoughts_token_count)
        except Exception as e:
            print("FALLA", m, razona, type(e).__name__, str(e)[:160].replace("\n", " "))
