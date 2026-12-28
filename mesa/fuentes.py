"""Las seis vicepresidencias y las fuentes que consulta cada una.

Cuatro siguen un sector (financiero, industria, logística y mercadeo) y llevan hasta dos noticias por edición; dos miran
la empresa completa (tecnología y estrategia) y llevan una. Cada una tiene fuentes propias, para que el informe no dependa de un solo medio. Si una fuente es general
(no solo de inteligencia artificial), `filtrar` indica que solo cuentan las notas que tratan de IA.
"""


def _dive(medio, sitio):
    """Los medios de Industry Dive publican su feed en la misma ruta."""
    return {"medio": medio, "url": f"https://www.{sitio}.com/feeds/news/", "filtrar": True}


VICEPRESIDENCIAS = [
    {
        "clave": "financiero",
        "nombre": "Sector financiero",
        "noticias": 2,
        "enfoque": ("inteligencia artificial en bancos, seguros, pagos, crédito, mercado de capitales y fintech: "
                    "fraude, riesgo, cobranza, atención, pagos hechos por agentes, inversión en tecnología, productividad "
                    "y supervisión. No incluye el comercio electrónico ni la tecnología de consumo"),
        "fuentes": [
            _dive("Banking Dive", "bankingdive"),
            _dive("Payments Dive", "paymentsdive"),
            _dive("CFO Dive", "cfodive"),
            {"medio": "Finextra", "url": "https://www.finextra.com/rss/headlines.aspx", "filtrar": True},
            {"medio": "American Banker", "url": "https://www.americanbanker.com/feed?rss=true", "filtrar": True},
            {"medio": "PYMNTS", "url": "https://www.pymnts.com/category/artificial-intelligence-2/feed/", "filtrar": True},
            {"medio": "Insurance Journal", "url": "https://www.insurancejournal.com/rss/news/", "filtrar": True},
            {"medio": "Finovate", "url": "https://finovate.com/feed/", "filtrar": True},
            {"medio": "La República", "url": "https://www.larepublica.co/rss/finanzas", "filtrar": True, "idioma": "es"},
            {"medio": "Valora Analitik", "url": "https://www.valoraanalitik.com/feed/", "filtrar": True, "idioma": "es"},
            {"medio": "Bloomberg Línea", "url": "https://www.bloomberglinea.com/arc/outboundfeeds/rss/?outputType=xml",
             "filtrar": True, "idioma": "es"},
        ],
    },
    {
        "clave": "industria",
        "nombre": "Industria y operaciones",
        "noticias": 2,
        "enfoque": ("inteligencia artificial en manufactura, energía, construcción y procesos de la empresa: robots, "
                    "visión artificial, mantenimiento predictivo, calidad, planeación, seguridad y trabajo en planta"),
        "fuentes": [
            _dive("Manufacturing Dive", "manufacturingdive"),
            _dive("Utility Dive", "utilitydive"),
            _dive("Construction Dive", "constructiondive"),
            _dive("HR Dive", "hrdive"),
            {"medio": "IndustryWeek", "url": ("https://www.industryweek.com/__rss/website-scheduled-content.xml"
                                              "?input=%7B%22sectionAlias%22%3A%22home%22%7D"), "filtrar": True},
            {"medio": "IEEE Spectrum", "url": "https://spectrum.ieee.org/feeds/topic/robotics.rss", "filtrar": True},
            {"medio": "IEEE Spectrum", "url": "https://spectrum.ieee.org/feeds/topic/artificial-intelligence.rss"},
            {"medio": "MIT News", "url": "https://news.mit.edu/rss/topic/artificial-intelligence2"},
            {"medio": "Robotics and Automation News", "url": "https://roboticsandautomationnews.com/feed/", "filtrar": True},
            {"medio": "Engineering.com", "url": "https://www.engineering.com/feed/", "filtrar": True},
        ],
    },
    {
        "clave": "logistica",
        "nombre": "Logística y cadena de suministro",
        "noticias": 2,
        "enfoque": ("inteligencia artificial en transporte, bodegas, inventarios, compras, comercio exterior y última "
                    "milla: planeación de la demanda, rutas, agentes que negocian fletes, robots de bodega y visibilidad"),
        "fuentes": [
            _dive("Supply Chain Dive", "supplychaindive"),
            _dive("Trucking Dive", "truckingdive"),
            _dive("Grocery Dive", "grocerydive"),
            {"medio": "FreightWaves", "url": "https://www.freightwaves.com/news/feed", "filtrar": True},
            {"medio": "The Loadstar", "url": "https://theloadstar.com/feed/", "filtrar": True},
            {"medio": "Logistics Viewpoints", "url": "https://logisticsviewpoints.com/feed/", "filtrar": True},
            {"medio": "Supply Chain Management Review", "url": "https://www.scmr.com/rss/news", "filtrar": True},
            {"medio": "DC Velocity", "url": "https://www.dcvelocity.com/rss", "filtrar": True},
            {"medio": "SupplyChainBrain", "url": "https://www.supplychainbrain.com/rss/articles", "filtrar": True},
            {"medio": "Food Logistics", "url": "https://www.foodlogistics.com/rss", "filtrar": True},
            {"medio": "Air Cargo Week", "url": "https://aircargoweek.com/feed/", "filtrar": True},
        ],
    },
    {
        "clave": "mercadeo",
        "nombre": "Mercadeo y ventas",
        "noticias": 2,
        "enfoque": ("inteligencia artificial en mercadeo, publicidad, búsqueda, comercio y servicio al cliente: compras "
                    "hechas por agentes, visibilidad en asistentes, creación de contenido, medición y resultados"),
        "fuentes": [
            _dive("Marketing Dive", "marketingdive"),
            _dive("Retail Dive", "retaildive"),
            _dive("CX Dive", "customerexperiencedive"),
            _dive("Social Media Today", "socialmediatoday"),
            {"medio": "MarTech", "url": "https://martech.org/feed/", "filtrar": True},
            {"medio": "Digiday", "url": "https://digiday.com/feed/", "filtrar": True},
            {"medio": "Modern Retail", "url": "https://www.modernretail.co/feed/", "filtrar": True},
            {"medio": "AdExchanger", "url": "https://www.adexchanger.com/feed/", "filtrar": True},
            {"medio": "Search Engine Journal", "url": "https://www.searchenginejournal.com/feed/", "filtrar": True},
            {"medio": "Practical Ecommerce", "url": "https://www.practicalecommerce.com/feed", "filtrar": True},
        ],
    },
    {
        "clave": "tecnologia",
        "nombre": "Tecnología y producto",
        "noticias": 1,
        "enfoque": ("modelos, plataformas y herramientas de inteligencia artificial que una empresa puede adoptar: "
                    "lanzamientos, agentes, capacidades nuevas en el software empresarial y cambios de proveedores"),
        "fuentes": [
            {"medio": "MIT Technology Review", "url": "https://www.technologyreview.com/topic/artificial-intelligence/feed"},
            {"medio": "OpenAI", "url": "https://openai.com/news/rss.xml"},
            {"medio": "Google", "url": "https://blog.google/technology/ai/rss/"},
            {"medio": "The Verge", "url": "https://www.theverge.com/rss/ai-artificial-intelligence/index.xml"},
            {"medio": "Ars Technica", "url": "https://arstechnica.com/ai/feed/"},
            {"medio": "ZDNET", "url": "https://www.zdnet.com/topic/artificial-intelligence/rss.xml"},
            {"medio": "Computerworld", "url": "https://www.computerworld.com/feed/", "filtrar": True},
            {"medio": "Xataka", "url": "https://www.xataka.com/feedburner.xml", "filtrar": True, "idioma": "es"},
        ],
    },
    {
        "clave": "estrategia",
        "nombre": "Estrategia y riesgo",
        "noticias": 1,
        "enfoque": ("decisiones de dirección sobre inteligencia artificial: retorno de la inversión, modelos de negocio y "
                    "precios, inversiones y adquisiciones, adopción y talento, regulación, seguridad e incidentes"),
        "fuentes": [
            {"medio": "TechCrunch", "url": "https://techcrunch.com/category/artificial-intelligence/feed/"},
            {"medio": "Crunchbase News", "url": "https://news.crunchbase.com/feed/", "filtrar": True},
            {"medio": "SaaStr", "url": "https://www.saastr.com/feed/", "filtrar": True},
            {"medio": "McKinsey & Company", "url": "https://www.mckinsey.com/insights/rss", "filtrar": True},
            {"medio": "MIT Sloan Management Review", "url": "https://sloanreview.mit.edu/feed/", "filtrar": True},
            _dive("CIO Dive", "ciodive"),
            _dive("Cybersecurity Dive", "cybersecuritydive"),
            {"medio": "The Verge", "url": "https://www.theverge.com/rss/policy/index.xml", "filtrar": True},
            {"medio": "Ars Technica", "url": "https://arstechnica.com/tech-policy/feed/", "filtrar": True},
            {"medio": "La República", "url": "https://www.larepublica.co/rss/", "filtrar": True, "idioma": "es"},
        ],
    },
]
