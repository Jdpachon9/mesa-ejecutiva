<p><a href="https://juandavidpachonmoya.com/"><picture><source media="(prefers-color-scheme: dark)" srcset="marca/jd-linea-claro.svg"><img src="marca/jd-linea.svg" alt="Juan David Pachón Moya" height="32"></picture></a></p>

# Mesa ejecutiva

Seis agentes de inteligencia artificial, cada uno con el rol de vicepresidente de un área, revisan todas las mañanas sus propias fuentes especializadas y preparan un informe de máximo dos páginas sobre las novedades de la IA aplicada a los negocios y a los procesos empresariales. El informe llega por correo electrónico antes de las seis de la mañana, en PDF y con referencias en normas APA.

[Ver el informe más reciente](https://jdpachon9.github.io/mesa-ejecutiva/)

## Cómo trabaja

1. Cada vicepresidencia lee sus fuentes (feeds RSS de medios especializados) y conserva las notas sobre IA publicadas en las últimas 30 horas que no hayan aparecido en informes anteriores.
2. Gemini evalúa esas candidatas desde la perspectiva del área y elige hasta dos. Para cada una redacta un titular, el hecho y su implicación para las empresas.
3. Un editor selecciona las tres noticias que un gerente debería conocer ese día y abre el informe con ellas.
4. El programa arma el PDF en formato APA, lo ajusta a dos páginas, lo envía por Gmail y lo archiva en este repositorio y en la página del proyecto.

## Vicepresidencias y fuentes

| Vicepresidencia | Qué sigue | Fuentes |
|---|---|---|
| Tecnología y producto | Modelos, plataformas y herramientas que una empresa puede adoptar | MIT Technology Review, OpenAI, Google, The Verge, Ars Technica, Hugging Face |
| Marketing y ventas | IA en publicidad, búsqueda, ventas y servicio al cliente | Marketing Dive, MarTech, Search Engine Land, Digiday, CX Dive |
| Monetización | Modelos de negocio, precios, ingresos, inversión y adquisiciones | Crunchbase News, TechCrunch, SaaStr, Stratechery, Payments Dive |
| Rentabilidad y finanzas | Retorno de la inversión, costos, productividad y adopción, con atención al sector financiero y a Colombia | McKinsey & Company, CFO Dive, CIO Dive, Banking Dive, La República |
| Procesos y operaciones | Automatización en operaciones, cadena de suministro, talento humano y *back office* | Supply Chain Dive, HR Dive, ZDNET, Amazon Web Services, Xataka |
| Gobernanza y riesgo | Regulación, cumplimiento, seguridad e incidentes | Cybersecurity Dive, TechCrunch, The Verge, Ars Technica |

Las fuentes de cada área están en [`mesa/fuentes.py`](mesa/fuentes.py). En los medios generales solo cuentan las notas que tratan de inteligencia artificial.

## Control de calidad

El modelo redacta, pero el código verifica antes de publicar:

- Solo se aceptan noticias que estaban en la lista entregada al modelo. Los enlaces, autores y fechas provienen del feed, nunca del texto generado.
- Toda cifra del resumen debe aparecer en la nota original. Si no aparece, se solicita una corrección; si el error persiste, la noticia queda por fuera.
- Si el modelo no responde, el informe se envía de todos modos con los titulares originales de cada área y una advertencia al pie.
- Una noticia publicada no se repite durante las tres semanas siguientes, aunque la cubran otros medios.

La implicación que acompaña cada noticia es un análisis del área, no un dato verificado, y así se indica en la página.

## Formato

El PDF sigue las normas APA, séptima edición: fuente de 11 puntos de la familia Arial, márgenes de 2,54 cm, número de página en el encabezado, títulos de nivel 1 y 2, citas autor-fecha y referencias en orden alfabético con sangría francesa. Para no superar las dos páginas usa interlineado sencillo; si el contenido excede ese límite, el programa retira primero la segunda noticia de las áreas con más material.

## Puesta en marcha

El flujo de GitHub Actions se ejecuta todos los días a las 5:41 a. m., hora de Colombia, y también puede lanzarse manualmente desde la pestaña *Actions*. Requiere estos secretos del repositorio:

| Secreto | Contenido |
|---|---|
| `GEMINI_API_KEY` | Clave de la API de Gemini |
| `GMAIL_USUARIO` | Cuenta de Gmail que envía el informe |
| `GMAIL_CLAVE_APP` | Contraseña de aplicación de esa cuenta (16 caracteres) |
| `CORREO_DESTINO` | Opcional. Si no existe, el informe llega a la misma cuenta |

Ninguna dirección de correo queda escrita en el código. Cada ejecución hace entre siete y trece consultas al modelo, de modo que cabe en el nivel gratuito de Gemini.

```bash
pip install -r requirements.txt
python -m unittest discover -s pruebas    # pruebas sin conexión: feeds, modelo y correo simulados
python -m mesa.informe_diario              # genera y envía el informe del día
```

## Antecedentes

La primera versión de la mesa (noviembre y diciembre de 2026) asesoraba a PriceX y luego a Quilate: los agentes conversaban con el chat del producto, investigaban noticias y proponían mejoras para votar. Publicaba actas diarias, pero nunca las enviaba por correo, de modo que sus resultados no llegaban a quien debía decidir. Esa versión se conserva en la rama [`v1-quilate`](https://github.com/Jdpachon9/mesa-ejecutiva/tree/v1-quilate).

El código se desarrolló con asistencia de inteligencia artificial. El planteamiento, la selección de fuentes y los criterios de calidad son de mi autoría.
