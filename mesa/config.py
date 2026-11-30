"""Ajustes de la mesa. Lo secreto llega por variables de entorno (los secretos de GitHub), nunca escrito aquí."""
import os
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
ZONA = "America/Bogota"

MODELO = os.environ.get("MESA_MODELO") or "gemini-3.5-flash-lite"
FICHA_PRODUCTO = os.environ.get("MESA_PRODUCTO") or "producto/pricex.md"
# Dónde está la copia del repositorio real del producto. El flujo diario la descarga en cada sesión.
CARPETA_PRODUCTO = os.environ.get("MESA_CARPETA_PRODUCTO") or "asesorado"

# Precios de lista de Gemini 3.5 Flash-Lite por millón de tokens (los mismos que usa PriceX para su caso de negocio)
PRECIO_ENTRADA_USD = 0.30
PRECIO_SALIDA_USD = 2.50
DOLAR_EN_PESOS = 3300

PAUSA_ENTRE_CONSULTAS = 4     # segundos: el nivel gratis de Gemini limita las consultas por minuto
INTENTOS = 3                  # por consulta, si Gemini responde con un error pasajero

# Investigación
DIAS_DE_NOTICIAS = 30
CANDIDATOS_POR_BUSQUEDA = 15
ARTICULOS_POR_VP = 4          # artículos leídos completos por vicepresidencia y sesión
INTENTOS_DE_LECTURA = 10      # artículos que intenta abrir antes de rendirse
PAUSA_GDELT = 6               # GDELT pide no más de una búsqueda cada 5 segundos
MAX_CARACTERES_ARTICULO = 3500
MAX_BYTES_PAGINA = 3_000_000
AGENTE_WEB = "mesa-ejecutiva/1.0 (+https://github.com/Jdpachon9/mesa-ejecutiva)"

# Las vicepresidencias usan PriceX antes de proponer. Con el nivel gratis de Gemini (unas 500 consultas al día por
# proyecto) caben unos 40 pedidos por vicepresidencia; con facturación activa caben los 100 y se puede ir más rápido.
CONSULTAS_POR_VP = int(os.environ.get("MESA_CONSULTAS_POR_VP") or 100)
LIMITE_DIARIO = int(os.environ.get("MESA_LIMITE_DIARIO") or 500)        # 0: sin límite (proyecto con facturación)
LLAMADAS_POR_MINUTO = int(os.environ.get("MESA_LLAMADAS_POR_MINUTO") or 12)
HILOS_DE_USO = int(os.environ.get("MESA_HILOS") or 2)
RESERVA_REUNION = 60          # consultas que se guardan para la reunión, para que el uso no la deje sin cuota
EJEMPLOS_DE_USO = 12          # conversaciones que ve cada vicepresidencia (y que puede citar)

# Mediciones con el uso real
DIAS_DE_USO = 30
DIAS_DE_PULSO = 7
COMISION_SUPUESTA = 0.04      # el supuesto del caso de negocio de PriceX: 4 % por venta

# Memoria y decisiones
DIAS_PARA_DECIDIR = 7         # después, el issue se cierra y lo que no se decidió queda «sin decisión»
DIAS_DE_MEMORIA = 90          # para no repetir ideas
UMBRAL_PARECIDO = 0.45        # similitud de palabras desde la cual una idea cuenta como repetida
PARA_DECIDIR_HOY = 3
