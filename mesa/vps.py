"""Las cinco vicepresidencias de la mesa: qué cuida cada una, qué mide y qué temas investiga.

Desde el 5 de diciembre de 2026 la mesa asesora Quilate, el proyecto fintech para la industria minera, y tiene un solo foco:
cómo gana dinero y cuánto. Por eso cada vicepresidencia mira la plata desde su área: Monetización, quién paga y
cuánto; Producto, qué tiene que hacer el sistema para que alguien lo pague; Tecnología, cuánto cuesta atender a cada
minero; Gobernanza, qué se puede cobrar sin romper la ley; y Marketing, cómo llegar a los primeros clientes que pagan.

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
        "mision": "Encontrar quién paga, por qué y cuánto, para que el proyecto deje utilidad desde el piloto.",
        "metricas": ["Ingreso por venta trazada", "Clientes que pagan", "Margen por minero activo al mes",
                     "Meses para cubrir los costos"],
        "temas": [
            _tema("tarifa_comprador", "Tarifa al comprador por lote trazado",
                  '("mineral traceability" OR "gold traceability" OR "responsible minerals" OR "emerald traceability")',
                  "trazabilidad oro esmeraldas carbón minerales comprador lote origen traceability gold emerald "
                  "minerals buyer supply chain", "trazabilidad de minerales compradores"),
            _tema("cliente_verificado", "Pago de la entidad por cliente verificado",
                  '("customer onboarding" OR "KYC" OR "customer acquisition cost") bank',
                  "cliente verificación banco adquisición onboarding KYC bank customer acquisition",
                  "costo de adquisición de clientes bancos"),
            _tema("margen_credito", "Parte del margen del crédito con un aliado",
                  '("embedded lending" OR "embedded finance" OR "loan origination")',
                  "crédito préstamo originación margen embedded lending loan origination credit",
                  "finanzas embebidas crédito"),
            _tema("comision_pagos", "Comisión por cada pago",
                  '("instant payments" OR "real-time payments" OR "payment fees")',
                  "pagos inmediatos comisión transferencias instant payments fees real-time Bre-B",
                  "pagos inmediatos Bre-B comisiones"),
            _tema("mineras_exportadoras", "Servicio para mineras y exportadoras",
                  '("artisanal mining" OR "small-scale mining") ("supply chain" OR "due diligence")',
                  "minería artesanal pequeña cadena suministro debida diligencia artisanal small-scale mining "
                  "supply chain due diligence", "minería artesanal cadena de suministro"),
            _tema("premio_responsable", "Premio por minería responsable",
                  '("Fairmined" OR "responsible gold" OR "responsible minerals" OR "ethical gemstones")',
                  "oro esmeraldas gemas minerales responsable premio certificación Fairmined responsible ethical gold "
                  "gemstones minerals premium", "minería responsable certificación"),
            _tema("fondos_cierre", "Administración de fondos de cierre",
                  '("mine closure" OR "closure bond" OR "reclamation bond" OR "environmental liabilities")',
                  "cierre de minas fondo garantía pasivos mine closure bond reclamation liabilities",
                  "cierre de minas fondos garantías"),
        ],
    },
    {
        "id": "producto",
        "nombre": "VP de Producto",
        "corto": "Producto",
        "color": "#2a6fdb",
        "mision": "Que el sistema haga lo que alguien está dispuesto a pagar, y que el piloto lo demuestre con cifras.",
        "metricas": ["Inscritos que completan el registro", "Expedientes listos para crédito",
                     "Ventas trazadas por minero al mes", "Mineros activos al tercer mes"],
        "temas": [
            _tema("expediente_credito", "Un expediente que un banco acepte",
                  '("alternative credit scoring" OR "credit scoring" OR "thin file")',
                  "puntaje crédito historial expediente scoring credit thin file alternative data",
                  "historial crediticio alternativo"),
            _tema("certificado_origen", "Certificado de origen y lote",
                  '("certificate of origin" OR "mine to market" OR "mineral traceability")',
                  "certificado origen lote trazabilidad mineral certificate origin traceability",
                  "certificado de origen de minerales"),
            _tema("whatsapp", "Atender todo por WhatsApp",
                  '("WhatsApp Business" OR "conversational banking" OR "WhatsApp banking")',
                  "WhatsApp chat conversacional bancos clientes conversational banking chatbot",
                  "banca por WhatsApp"),
            _tema("piloto", "Un piloto que convenza",
                  '("pilot program" OR "proof of concept") (fintech OR "financial inclusion")',
                  "piloto prueba resultados inclusión financiera pilot proof concept fintech inclusion",
                  "piloto fintech inclusión financiera"),
            _tema("ahorro_cierre", "Ahorro para el cierre de la mina",
                  '("micro-savings" OR "goal-based savings" OR "savings habits")',
                  "ahorro metas microahorro hábito savings micro-savings goal", "microahorro inclusión financiera"),
            _tema("tablero_aliados", "Tablero para compradores y entidades",
                  '("supply chain transparency" OR "traceability platform" OR "compliance dashboard")',
                  "tablero transparencia cumplimiento plataforma dashboard transparency compliance platform",
                  "plataforma de trazabilidad cumplimiento"),
        ],
    },
    {
        "id": "tecnologia",
        "nombre": "VP de Tecnología y Desarrollo",
        "corto": "Tecnología",
        "color": "#e07a1f",
        "mision": "Que atender a cada minero y cada pago cueste poco, para que el margen no se vaya en operar.",
        "metricas": ["Costo por minero al mes", "Costo por respuesta con IA", "Costo por conversación de WhatsApp",
                     "Mensajes atendidos sin IA"],
        "temas": [
            _tema("costo_whatsapp", "Costo de atender por WhatsApp",
                  '("WhatsApp Business API" OR "WhatsApp pricing" OR "business messaging")',
                  "WhatsApp precio mensajes costo conversaciones pricing messaging business API",
                  "precios WhatsApp Business"),
            _tema("pagos_inmediatos", "Conexión a pagos inmediatos",
                  '("Bre-B" OR "instant payments" OR "Pix")',
                  "Bre-B pagos inmediatos llaves Pix instant payments interoperability",
                  "Bre-B pagos inmediatos"),
            _tema("trazabilidad_digital", "Trazabilidad digital de minerales",
                  '("mineral traceability" OR "blockchain traceability" OR "digital traceability") (gold OR emeralds OR coal OR minerals)',
                  "trazabilidad digital blockchain registro oro esmeraldas carbón minerales traceability blockchain "
                  "registry gold emeralds coal minerals", "trazabilidad digital de minerales"),
            _tema("costo_ia", "Costo de la IA por respuesta",
                  '("inference costs" OR "token prices" OR "LLM pricing")',
                  "costo costos precio tokens inferencia cost costs pricing tokens inference",
                  "precios modelos de lenguaje"),
            _tema("identidad", "Verificar identidad a bajo costo",
                  '("digital identity" OR "eKYC" OR "identity verification")',
                  "identidad digital verificación biometría identity verification eKYC biometric",
                  "identidad digital verificación"),
            _tema("satelite", "Verificar la mina con imágenes de satélite",
                  '("satellite imagery" OR "remote sensing" OR "satellite monitoring") mining',
                  "satélite imágenes monitoreo minería satellite imagery remote sensing mining",
                  "monitoreo satelital minería"),
        ],
    },
    {
        "id": "gobernanza",
        "nombre": "VP de Seguridad y Gobernanza",
        "corto": "Gobernanza",
        "color": "#c2185b",
        "mision": "Que cada forma de cobrar sea legal y no ponga en riesgo al minero ni al proyecto.",
        "metricas": ["Cobros que necesitan licencia", "Ventas que quedan en revisión", "Datos personales guardados",
                     "Propuestas bloqueadas"],
        "temas": [
            _tema("lavado_oro", "Lavado de activos con minerales",
                  '("illegal gold" OR "gold smuggling" OR "illegal mining" OR "emerald smuggling" OR "illegal coal")',
                  "oro esmeraldas carbón minerales ilegal lavado contrabando minería ilegal illegal gold mining "
                  "smuggling laundering", "lavado de activos minería ilegal"),
            _tema("licencias", "Licencias y vigilancia financiera",
                  '("payment license" OR "fintech regulation" OR "regulatory sandbox")',
                  "licencia regulación fintech superintendencia sandbox license regulation regulatory",
                  "regulación fintech Colombia"),
            _tema("datos_personales", "Datos personales (Ley 1581 de 2012)", '("data protection" OR "personal data")',
                  "datos personales protección privacidad data protection privacy personal",
                  "protección de datos personales Colombia"),
            _tema("consumidor_financiero", "Protección del consumidor financiero",
                  '("financial consumer protection" OR "predatory lending" OR "consumer credit")',
                  "consumidor financiero crédito abusivo protección consumer protection predatory lending",
                  "protección al consumidor financiero"),
            _tema("mercurio", "Mercurio y exigencias ambientales",
                  '("mercury" OR "Minamata") (mining OR gold)',
                  "mercurio ambiental minería contaminación mercury Minamata mining pollution",
                  "mercurio minería de oro"),
            _tema("transparencia_ia", "Transparencia de la IA", '"artificial intelligence" (regulation OR transparency)',
                  "inteligencia artificial regulación transparencia artificial intelligence regulation transparency",
                  "regulación inteligencia artificial"),
        ],
    },
    {
        "id": "marketing",
        "nombre": "VP de Marketing y Comercial",
        "corto": "Marketing",
        "color": "#6a4ce2",
        "mision": "Conseguir los primeros clientes que pagan: compradores, entidades y asociaciones, empezando por los "
                  "contactos del congreso de Ibagué.",
        "metricas": ["Contactos que responden", "Reuniones agendadas", "Cartas de intención firmadas",
                     "Inscritos por semana"],
        "temas": [
            _tema("compradores", "Vender a compradores y exportadores de minerales",
                  '("gold buyers" OR "gold exporters" OR "emerald exporters" OR "coal traders" OR "mineral traders")',
                  "comprador compradores exportador refinería comercializadora oro esmeraldas carbón gold buyers "
                  "exporters emerald coal mineral traders", "comercializadoras de minerales exportadores"),
            _tema("cooperativas", "Alianza con cooperativas financieras",
                  '("credit union" OR "cooperative bank" OR "microfinance")',
                  "cooperativa cooperativas microfinanzas crédito credit union cooperative microfinance",
                  "cooperativas financieras microcrédito"),
            _tema("gremios", "Gremios y asociaciones mineras",
                  '("mining association" OR "miners association" OR "mining cooperative")',
                  "gremio asociación cooperativa mineros mining association miners cooperative",
                  "asociaciones de mineros"),
            _tema("mineras_grandes", "Mineras grandes con pequeños mineros en su cadena",
                  '("mining company" OR "gold miner" OR "coal mining company") ("small-scale miners" OR "artisanal miners")',
                  "minera empresa pequeños mineros alianza mining company small-scale artisanal miners",
                  "minera alianza pequeños mineros"),
            _tema("inversion", "Inversión de impacto y capital semilla",
                  '("impact investment" OR "impact investors" OR "pre-seed") (fintech OR mining)',
                  "inversión impacto inversionistas semilla capital impact investment investors pre-seed",
                  "inversión de impacto fintech"),
            _tema("precio_valor", "Precio y propuesta de valor",
                  '("pricing strategy" OR "willingness to pay" OR "B2B pricing")',
                  "precio precios valor disposición pagar pricing willingness pay value",
                  "estrategia de precios"),
        ],
    },
]

POR_ID = {vp["id"]: vp for vp in VPS}
REVISORA = "gobernanza"  # revisa las propuestas de las otras cuatro

# Qué partes del README del producto lee cada vicepresidencia, además de las que leen todas (por título de sección)
SECCIONES_COMUNES = ["El problema, en cifras", "Cómo funciona"]
SECCIONES = {
    "monetizacion": ["Modelo de negocio y ruta regulatoria", "Ya funciona en otros países", "Cómo se mide la tracción"],
    "producto": ["Qué está construido", "Cómo se mide la tracción"],
    "tecnologia": ["Qué está construido", "Modelo de negocio y ruta regulatoria"],
    "gobernanza": ["Qué está construido", "Modelo de negocio y ruta regulatoria"],
    "marketing": ["Por qué ahora", "Qué buscamos", "Quién está detrás"],
}

# Los temas de cuando la mesa asesoraba a PriceX (actas 1 a 4): solo sirven para mostrar bien esas actas.
TEMAS_RETIRADOS = {
    "afiliados": "Comisiones de afiliados", "premium_pymes": "Plan pago para pymes",
    "publicidad": "Publicidad que no engaña", "alertas_pagas": "Alertas de precio pagas",
    "servicio_empresas": "Servicio para empresas", "datos_agregados": "Datos agregados de demanda",
    "alertas_precio": "Avisos de bajada de precio", "historial_precio": "Historial de precios",
    "comparar": "Comparar opciones lado a lado", "voz_foto": "Pedir con voz o con foto",
    "explicar_descartes": "Explicar por qué descarta", "movil": "Experiencia en el celular",
    "costo_modelo": "Costo por pedido", "latencia": "Tiempo de respuesta", "evaluacion": "Evaluación continua",
    "observabilidad": "Seguimiento de los agentes", "catalogo_real": "Conexión a un catálogo real",
    "busqueda_semantica": "Búsqueda por significado", "consumidor": "Derechos del consumidor (Ley 1480 de 2011)",
    "instrucciones_escondidas": "Instrucciones escondidas", "retencion": "Cuánto tiempo guardar los datos",
    "precios_enganosos": "Precios y descuentos engañosos", "canales": "Canales para llegar", "alianzas": "Alianzas",
    "temporadas": "Temporadas de compra", "buscadores": "Aparecer en buscadores y asistentes",
    "embudo_demo": "Embudo de la página de prueba", "comunidad": "Comunidad y voz a voz",
}


def tema(vp_id, tema_id):
    return next(t for t in POR_ID[vp_id]["temas"] if t["id"] == tema_id)


def nombre_tema(vp_id, tema_id):
    """El nombre de un tema, también de los que ya no se investigan (para las actas viejas)."""
    for t in POR_ID[vp_id]["temas"]:
        if t["id"] == tema_id:
            return t["nombre"]
    return TEMAS_RETIRADOS.get(tema_id) or str(tema_id).replace("_", " ").capitalize()
