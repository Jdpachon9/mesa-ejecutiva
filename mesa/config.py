"""Ajustes del informe diario. Las claves llegan por variables de entorno (secretos de GitHub) y nunca se escriben aquí."""
import os
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
ZONA = "America/Bogota"

MODELO = os.environ.get("MESA_MODELO") or "gemini-3.5-flash-lite"

# Ventana de noticias
HORAS_DE_NOTICIAS = 30        # lo publicado desde la mañana anterior, con margen
HORAS_AMPLIADAS = 72          # si una vicepresidencia queda con menos de dos candidatas
CANDIDATAS_POR_VP = 14        # las más recientes que evalúa cada vicepresidencia
NOTICIAS_POR_VP = 2
DIAS_SIN_REPETIR = 21         # una noticia ya publicada no vuelve a salir en ese plazo
UMBRAL_PARECIDO = 0.6         # titulares con esta similitud cuentan como la misma noticia

# Lectura
MAX_CARACTERES_EXTRACTO = 1800
MIN_PALABRAS_RESUMEN = 35     # si el resumen del feed es más corto, se intenta leer el artículo
TIEMPO_DE_DESCARGA = 20
MAX_BYTES_PAGINA = 3_000_000
AGENTE_WEB = "mesa-ejecutiva/2.0 (+https://github.com/Jdpachon9/mesa-ejecutiva)"

# Modelo
PAUSA_ENTRE_CONSULTAS = 4     # segundos; el nivel gratuito de Gemini limita las consultas por minuto
INTENTOS = 3

# Documento
PAGINAS_MAXIMAS = 2
FRASES_ESENCIALES = 3

# Archivos
CARPETA_INFORMES = RAIZ / "informes"
ARCHIVO_ESTADO = RAIZ / "estado" / "publicadas.json"
CARPETA_SITIO = RAIZ / "sitio"
INFORMES_EN_EL_SITIO = 30
