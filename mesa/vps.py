"""Las cinco vicepresidencias de la mesa: qué cuida cada una, qué mide y qué temas investiga.

Cada tema trae:
- busqueda: las palabras para GDELT, en inglés, porque GDELT busca sobre traducciones al inglés de noticias en 65
  idiomas. La mesa la corre dos veces: con fuentes en español y con fuentes en inglés.
- claves: palabras en español y en inglés para escoger, dentro de cada artículo, los párrafos que tocan el tema.
- es: una búsqueda en español para Google Noticias, que se usa solo si GDELT no responde (trae titulares, no artículos).

El algoritmo de aprendizaje elige cada mañana un tema por vicepresidencia (ver bandido.py). Los colores pasaron el
validador de paletas en este orden (separación con daltonismo y contraste sobre blanco).
"""


def _tema(id_, nombre, busqueda, claves, es):
    return {"id": id_, "nombre": nombre, "busqueda": busqueda, "claves": claves.split(), "es": es}


VPS = [
    {
        "id": "monetizacion",
        "nombre": "VP de Monetización",
        "corto": "Monetización",
        "color": "#1f8a4c",
        "mision": "Encontrar cómo el producto gana dinero sin perder la confianza de quien compra.",
        "metricas": ["Ingreso por cada 1.000 pedidos", "Ventas por cada 100 conversaciones",
                     "Costo por pedido", "Margen por venta"],
        "temas": [
            _tema("afiliados", "Comisiones de afiliados",
                  '("affiliate marketing" OR "affiliate program" OR "affiliate commissions")',
                  "afiliado afiliados comisión comisiones affiliate commission", "programa de afiliados comisiones"),
            _tema("premium_pymes", "Plan pago para pymes", '("small business" OR "small businesses") subscription',
                  "pymes suscripción plan small business subscription", "pymes suscripción herramientas digitales"),
            _tema("publicidad", "Publicidad que no engaña", '("retail media" OR "sponsored products")',
                  "publicidad anuncios patrocinados retail media advertising sponsored", "retail media publicidad"),
            _tema("alertas_pagas", "Alertas de precio pagas", '("price tracking" OR "price alerts")',
                  "precio precios alerta alertas price tracking alert", "alertas de precio compras"),
            _tema("servicio_empresas", "Servicio para empresas", '("agentic commerce" OR "shopping agent")',
                  "agente agentes comercio empresas agentic agent commerce retailers", "comercio agéntico agentes de compra"),
            _tema("datos_agregados", "Datos agregados de demanda", '("consumer insights" OR "demand forecasting")',
                  "demanda consumidores datos tendencias demand consumer insights data", "datos de demanda consumidores"),
        ],
    },
    {
        "id": "producto",
        "nombre": "VP de Producto",
        "corto": "Producto",
        "color": "#2a6fdb",
        "mision": "Que cada pedido termine en la compra correcta, con menos esfuerzo para la persona.",
        "metricas": ["Pedidos con opciones que cumplen todo", "Mejor opción en el primer puesto",
                     "Preguntas antes de recomendar", "Mensajes por sesión"],
        "temas": [
            _tema("alertas_precio", "Avisos de bajada de precio", '("price drop" OR "price alerts") shoppers',
                  "precio bajada alerta compradores price drop alert shoppers", "alertas bajada de precio"),
            _tema("historial_precio", "Historial de precios", '("price history" OR "fake discounts")',
                  "historial precios descuentos falsos price history discounts", "descuentos falsos precios inflados"),
            _tema("comparar", "Comparar opciones lado a lado", '("product comparison" OR "compare prices")',
                  "comparar comparación precios opciones compare comparison prices", "comparador de precios"),
            _tema("voz_foto", "Pedir con voz o con foto", '("visual search" OR "voice shopping" OR "voice commerce")',
                  "voz foto imagen búsqueda visual voice visual search image", "búsqueda por voz compras"),
            _tema("explicar_descartes", "Explicar por qué descarta",
                  '("recommendation transparency" OR "explainable recommendations" OR "shopper trust")',
                  "confianza explicación recomendaciones transparencia trust explain recommendations",
                  "confianza en recomendaciones de compra"),
            _tema("movil", "Experiencia en el celular", '("mobile commerce" OR "mobile shopping")',
                  "celular móvil compras mobile shopping commerce app", "compras desde el celular"),
        ],
    },
    {
        "id": "tecnologia",
        "nombre": "VP de Tecnología y Desarrollo",
        "corto": "Tecnología",
        "color": "#e07a1f",
        "mision": "Que el sistema sea más barato, más rápido y más confiable de operar.",
        "metricas": ["Costo por pedido", "Tiempo de respuesta", "Consultas al modelo por mensaje",
                     "Fallos del modelo"],
        "temas": [
            _tema("costo_modelo", "Costo por pedido", '("inference costs" OR "token prices" OR "LLM pricing")',
                  "costo costos precio tokens inferencia cost costs pricing tokens inference", "precios modelos de lenguaje"),
            _tema("latencia", "Tiempo de respuesta", '("LLM latency" OR "inference speed" OR "faster inference")',
                  "latencia velocidad tiempo respuesta latency speed faster response", "velocidad modelos de lenguaje"),
            _tema("evaluacion", "Evaluación continua", '("LLM evaluation" OR "model evaluation" OR "evals")',
                  "evaluación pruebas calidad evaluation evals testing quality benchmark", "evaluación de modelos de lenguaje"),
            _tema("observabilidad", "Seguimiento de los agentes", '("agent observability" OR "LLM observability")',
                  "monitoreo seguimiento agentes observability monitoring tracing agents", "monitoreo de agentes de IA"),
            _tema("catalogo_real", "Conexión a un catálogo real", '("product catalog" OR "marketplace API")',
                  "catálogo API marketplace vendedores catalog marketplace sellers integration", "API marketplace catálogo"),
            _tema("busqueda_semantica", "Búsqueda por significado", '("semantic search" OR "vector search")',
                  "búsqueda semántica vectores semantic search vector embeddings", "búsqueda semántica"),
        ],
    },
    {
        "id": "gobernanza",
        "nombre": "VP de Seguridad y Gobernanza",
        "corto": "Gobernanza",
        "color": "#c2185b",
        "mision": "Que el producto cumpla la ley y merezca confianza, sin frenar al equipo.",
        "metricas": ["Publicaciones con instrucciones escondidas que se cuelan", "Datos personales guardados",
                     "Propuestas bloqueadas", "Reclamos de usuarios"],
        "temas": [
            _tema("datos_personales", "Datos personales (Ley 1581 de 2012)", '("data protection" OR "personal data")',
                  "datos personales protección privacidad data protection privacy personal",
                  "protección de datos personales Colombia"),
            _tema("consumidor", "Derechos del consumidor (Ley 1480 de 2011)",
                  '("consumer protection" OR "consumer rights") ecommerce',
                  "consumidor consumidores derechos comercio consumer protection rights ecommerce",
                  "protección al consumidor comercio electrónico"),
            _tema("transparencia_ia", "Transparencia de la IA", '"artificial intelligence" (regulation OR transparency)',
                  "inteligencia artificial regulación transparencia artificial intelligence regulation transparency",
                  "regulación inteligencia artificial"),
            _tema("instrucciones_escondidas", "Instrucciones escondidas", '("prompt injection" OR "jailbreak")',
                  "instrucciones inyección ataque prompt injection jailbreak attack",
                  "inyección de instrucciones inteligencia artificial"),
            _tema("retencion", "Cuánto tiempo guardar los datos", '("data retention" OR "data minimization")',
                  "retención datos minimización retention minimization data", "retención de datos privacidad"),
            _tema("precios_enganosos", "Precios y descuentos engañosos",
                  '("misleading advertising" OR "deceptive pricing" OR "dark patterns")',
                  "engañosa engañosos publicidad precios misleading deceptive pricing dark patterns",
                  "publicidad engañosa precios"),
        ],
    },
    {
        "id": "marketing",
        "nombre": "VP de Marketing y Comercial",
        "corto": "Marketing",
        "color": "#6a4ce2",
        "mision": "Que la gente correcta conozca el producto, lo pruebe y vuelva.",
        "metricas": ["Visitantes por semana", "Sesiones con un pedido completo", "Visitantes que vuelven",
                     "Costo por visitante"],
        "temas": [
            _tema("canales", "Canales para llegar", '("social commerce" OR "influencer marketing")',
                  "redes sociales influenciadores canales social commerce influencer", "comercio social influenciadores"),
            _tema("alianzas", "Alianzas", '("strategic alliance" OR "retail partnership") ecommerce',
                  "alianza alianzas socios partnership alliance partners", "alianzas comercio electrónico"),
            _tema("temporadas", "Temporadas de compra",
                  '("Black Friday" OR "Cyber Monday" OR "holiday shopping" OR "Christmas shopping")',
                  "temporada navidad ventas compras holiday christmas season sales", "temporada de compras navidad"),
            _tema("buscadores", "Aparecer en buscadores y asistentes",
                  '("generative engine optimization" OR "search engine optimization" OR "answer engine")',
                  "buscadores posicionamiento búsqueda search engine optimization answer", "posicionamiento en buscadores"),
            _tema("embudo_demo", "Embudo de la página de prueba",
                  '("product-led growth" OR "conversion rate" OR "free trial")',
                  "conversión prueba gratis embudo conversion trial funnel onboarding", "tasa de conversión"),
            _tema("comunidad", "Comunidad y voz a voz", '("word of mouth" OR "referral program" OR "brand community")',
                  "comunidad recomendación referidos voz community referral word mouth", "recomendaciones voz a voz"),
        ],
    },
]

POR_ID = {vp["id"]: vp for vp in VPS}
REVISORA = "gobernanza"  # revisa las propuestas de las otras cuatro

# Qué partes del README del producto lee cada vicepresidencia, además de las que leen todas (por número de sección)
SECCIONES_COMUNES = ["1", "2"]
SECCIONES = {"monetizacion": ["7", "8"], "producto": ["3", "6"], "tecnologia": ["4", "6"], "gobernanza": ["9"],
             "marketing": ["8"]}


def tema(vp_id, tema_id):
    return next(t for t in POR_ID[vp_id]["temas"] if t["id"] == tema_id)
