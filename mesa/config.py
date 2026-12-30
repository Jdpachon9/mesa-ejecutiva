"""Ajustes del informe diario. La clave de Gemini llega por una variable de entorno (secreto de GitHub)."""
import os
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
ZONA = "America/Bogota"
HORA_DE_CIERRE = 18           # desde las 6 p. m. se prepara la edición del día siguiente, como en un periódico
HORA_DE_APERTURA = 6          # hasta las 6 a. m. se puede completar una edición a la que le falta alguna sección

MODELO = os.environ.get("MESA_MODELO") or "gemini-3.5-flash-lite"
MODELO_SUPLENTE = "gemini-3.1-flash-lite"     # responde cuando el principal está saturado

# Ventana de noticias
HORAS_RECIENTES = 30          # lo publicado desde la mañana anterior; es lo que prefiere cada vicepresidencia
HORAS_MAXIMAS = 168           # hasta una semana atrás, para los sectores que publican poco o en temporadas quietas
CANDIDATAS_POR_VP = 18        # las más recientes que evalúa cada vicepresidencia
DIAS_SIN_REPETIR = 21         # una noticia ya publicada no vuelve a salir en ese plazo
UMBRAL_PARECIDO = 0.6         # titulares con esta similitud cuentan como la misma noticia

# Lectura
MAX_CARACTERES_SELECCION = 600    # de cada candidata, para escoger
MAX_CARACTERES_ARTICULO = 9000    # de cada noticia escogida, para redactar
RESERVAS = 2                  # noticias de más que escoge cada sección, por si alguna no se puede leer completa
PALABRAS_COMPLETA = 120       # con menos, solo se tiene el resumen del medio, que suele venir cortado
PALABRAS_PRINCIPAL = 220      # lo que necesita la noticia que abre la edición
TIEMPO_DE_DESCARGA = 20
MAX_BYTES_PAGINA = 3_000_000
AGENTE_WEB = "mesa-ejecutiva/3.0 (+https://github.com/Jdpachon9/mesa-ejecutiva)"

# Modelo
PAUSA_ENTRE_CONSULTAS = 4     # segundos; el nivel gratuito de Gemini limita las consultas por minuto
ESPERAS = (15, 30, 60)        # segundos antes de insistir cuando el modelo está saturado
ESPERA_TOTAL = 600            # segundos de espera que se permite toda la edición
VUELTAS_EXTRA = (90, 240)     # segundos antes de volver a intentar las secciones que quedaron sin redactar
SECCIONES_MINIMAS = 4         # con menos secciones redactadas, la edición no se publica y queda para el próximo intento

# Documento
PAGINAS_MAXIMAS = 3
FRASES_ESENCIALES = 3
CIFRAS_DEL_DIA = 3

# Archivos
CARPETA_INFORMES = RAIZ / "informes"
ARCHIVO_ESTADO = RAIZ / "estado" / "publicadas.json"
CARPETA_SITIO = RAIZ / "sitio"
