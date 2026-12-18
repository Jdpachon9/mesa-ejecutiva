"""Las seis vicepresidencias y las fuentes que consulta cada una.

Cada vicepresidencia tiene fuentes propias, para que el informe no dependa de un solo medio. Si una fuente es general
(no solo de inteligencia artificial), `filtrar` indica que solo cuentan las notas que hablan de IA.
"""

VICEPRESIDENCIAS = [
    {
        "clave": "tecnologia",
        "nombre": "Tecnología y producto",
        "enfoque": ("modelos, plataformas y herramientas de inteligencia artificial que una empresa puede adoptar: "
                    "lanzamientos, agentes, capacidades nuevas en el software empresarial y cambios de proveedores"),
        "fuentes": [
            {"medio": "MIT Technology Review", "url": "https://www.technologyreview.com/topic/artificial-intelligence/feed"},
            {"medio": "OpenAI", "url": "https://openai.com/news/rss.xml"},
            {"medio": "Google", "url": "https://blog.google/technology/ai/rss/"},
            {"medio": "The Verge", "url": "https://www.theverge.com/rss/ai-artificial-intelligence/index.xml"},
            {"medio": "Ars Technica", "url": "https://arstechnica.com/ai/feed/"},
            {"medio": "Hugging Face", "url": "https://huggingface.co/blog/feed.xml"},
        ],
    },
    {
        "clave": "marketing",
        "nombre": "Marketing y ventas",
        "enfoque": ("uso de la IA en marketing, publicidad, búsqueda, ventas y servicio al cliente: herramientas, "
                    "campañas, cambios en buscadores y resultados medibles"),
        "fuentes": [
            {"medio": "Marketing Dive", "url": "https://www.marketingdive.com/feeds/news/", "filtrar": True},
            {"medio": "MarTech", "url": "https://martech.org/feed/", "filtrar": True},
            {"medio": "Search Engine Land", "url": "https://searchengineland.com/feed", "filtrar": True},
            {"medio": "Digiday", "url": "https://digiday.com/feed/", "filtrar": True},
            {"medio": "CX Dive", "url": "https://www.customerexperiencedive.com/feeds/news/", "filtrar": True},
        ],
    },
    {
        "clave": "monetizacion",
        "nombre": "Monetización",
        "enfoque": ("cómo se gana dinero con la IA: modelos de negocio, precios y planes, ingresos de las empresas del "
                    "sector, rondas de inversión, adquisiciones y nuevos productos pagos"),
        "fuentes": [
            {"medio": "Crunchbase News", "url": "https://news.crunchbase.com/feed/", "filtrar": True},
            {"medio": "TechCrunch", "url": "https://techcrunch.com/category/venture/feed/", "filtrar": True},
            {"medio": "SaaStr", "url": "https://www.saastr.com/feed/", "filtrar": True},
            {"medio": "Stratechery", "url": "https://stratechery.com/feed/", "filtrar": True},
            {"medio": "Payments Dive", "url": "https://www.paymentsdive.com/feeds/news/", "filtrar": True},
        ],
    },
    {
        "clave": "rentabilidad",
        "nombre": "Rentabilidad y finanzas",
        "enfoque": ("retorno de la inversión en IA, costos, productividad, presupuestos de tecnología y adopción en "
                    "empresas, con atención especial al sector financiero y a Colombia"),
        "fuentes": [
            {"medio": "McKinsey & Company", "url": "https://www.mckinsey.com/insights/rss", "filtrar": True},
            {"medio": "CFO Dive", "url": "https://www.cfodive.com/feeds/news/", "filtrar": True},
            {"medio": "CIO Dive", "url": "https://www.ciodive.com/feeds/news/", "filtrar": True},
            {"medio": "Banking Dive", "url": "https://www.bankingdive.com/feeds/news/", "filtrar": True},
            {"medio": "La República", "url": "https://www.larepublica.co/rss/", "filtrar": True, "idioma": "es"},
        ],
    },
    {
        "clave": "procesos",
        "nombre": "Procesos y operaciones",
        "enfoque": ("automatización de procesos con IA en operaciones, cadena de suministro, logística, talento humano, "
                    "atención y back office: casos, implementaciones y resultados"),
        "fuentes": [
            {"medio": "Supply Chain Dive", "url": "https://www.supplychaindive.com/feeds/news/", "filtrar": True},
            {"medio": "HR Dive", "url": "https://www.hrdive.com/feeds/news/", "filtrar": True},
            {"medio": "ZDNET", "url": "https://www.zdnet.com/topic/artificial-intelligence/rss.xml"},
            {"medio": "Amazon Web Services", "url": "https://aws.amazon.com/blogs/machine-learning/feed/"},
            {"medio": "Xataka", "url": "https://www.xataka.com/feedburner.xml", "filtrar": True, "idioma": "es"},
        ],
    },
    {
        "clave": "gobernanza",
        "nombre": "Gobernanza y riesgo",
        "enfoque": ("regulación, cumplimiento, seguridad y riesgos de la IA para las empresas: leyes, sanciones, "
                    "incidentes, estándares y políticas de uso responsable"),
        "fuentes": [
            {"medio": "Cybersecurity Dive", "url": "https://www.cybersecuritydive.com/feeds/news/", "filtrar": True},
            {"medio": "TechCrunch", "url": "https://techcrunch.com/category/government-policy/feed/", "filtrar": True},
            {"medio": "The Verge", "url": "https://www.theverge.com/rss/policy/index.xml", "filtrar": True},
            {"medio": "Ars Technica", "url": "https://arstechnica.com/tech-policy/feed/", "filtrar": True},
        ],
    },
]
